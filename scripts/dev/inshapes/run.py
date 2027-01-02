"""Derive-input-shapes (reports/derive_input_shapes.md): a harness that varies one input-shape constant at a time.

    python scripts/dev/inshapes/run.py copy                    # scratch copy of scripts/ at HEAD (git archive)
    python scripts/dev/inshapes/run.py base                    # control walk, this tree's code  -> base_tree.npy
    python <scratch>/src/scripts/dev/inshapes/run.py base      # the same from the unpatched copy -> base_src.npy
    python scripts/dev/inshapes/run.py same                    # acceptance: the two agree to 0, control v itself 0
    python scripts/dev/inshapes/run.py mutate [IDEA...]        # fields only: a grid value moves om_* fields, today's none
    python scripts/dev/inshapes/run.py var IDEA VALUE [...]    # one variant per VALUE (patched copy, fields, walk)
    python scripts/dev/inshapes/run.py grid IDEA [IDEA...]     # every grid value of the ideas, INSHAPES_PROCS at a time

Offline, numpy. Not read by any build. Writes only under INSHAPES_OUT (scratch) and reports/registry/.

Method (scripts/dev/stage11/run.py's walk, redo R4's proxy): a variant is own_model with ONE text substitution (an
inline literal cannot be set from outside), applied to a hard-linked copy of the scratch tree, each substitution
asserting that the original line (lines.json) is at its line number and occurs exactly once. Every om_* field is
re-made under the patched code, the Base model refitted each week on earlier weeks and scored against the control on
identical rows. The control rows (today's fields) are saved once by `base` and read by every variant, so a patched
tree never rebuilds them. A PROXY idea (a Blend-only column) adds the column(s) to the Base inputs; its control is the
same widened model at today's value (a diagnostic, never adoptable). The worktree's scripts/ is never edited."""
from __future__ import annotations

import gzip
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
TREE = HERE.parents[3]                       # the tree this file runs from (worktree, scratch src, or a variant)
OUT = Path(os.environ.get("INSHAPES_OUT", "/tmp/claude-0/s/411218860976/scratchpad/inshapes"))
WT = Path(os.environ.get("INSHAPES_WT", "/home/user/nfl_fantasy/.claude/worktrees/derive9"))
REG = WT / "reports" / "registry" / "derive_input_shapes_20270102.jsonl"
LINES = json.loads((HERE.parent / "lines.json").read_text())
OM_PY, PROXY_POS = "scripts/own_model.py", ("RB", "WR", "TE")
INF = 1e9                                    # "no decay" on a half-life scale


def sub(file, line, old, new, count=1):
    """One text substitution: `old` -> `new` (count times) on file:line, whose text must equal lines.json's."""
    return {"file": file, "line": line, "old": old, "new": new, "count": count}


def win(lines_counts, fmt="[-{v}:]", old=None):
    return lambda v, L=lines_counts, f=fmt, o=old: [sub(OM_PY, ln, o[ln] if isinstance(o, dict) else o, f.format(v=v), c)
                                                    for ln, c in L.items()]


# idea -> today, grid (today's included), kind ("base" or "proxy"), subs(value) or column(cols, pos, value),
# extras (the proxy's added inputs), hold (fields kept at the control's value), bound (the registered BOUND cell).
# Grids and BOUND cells are the registry's, word for word; nothing here is scored before its line is registered.
IDEAS = {
    "L2_WINDOW": dict(kind="base", today=2, grid=[1, 2, 3, 4, 5, 6, 8], bound="om_l2 3+ points from om_shr",
                      subs=win({866: 1, 904: 1}, old="[-2:]")),
    "NTD_WINDOW": dict(kind="base", today=6, grid=[3, 4, 5, 6, 8, 10, 12, 16], bound="games this season 1-4",
                       subs=lambda v: [sub(OM_PY, 867, "last[-6:]", f"last[-{v}:]")]),
    "TD_WINDOW": dict(kind="base", today=8, grid=[4, 6, 8, 10, 12, 16, 24, 32], bound="om_td top fifth of position",
                      subs=lambda v: [sub(OM_PY, 867, "last[-8:]", f"last[-{v}:]")]),
    "HOT_WINDOW": dict(kind="base", today=3, grid=[1, 2, 3, 4, 5, 6, 8], bound="|om_hot| equal to the window",
                       subs=win({907: 1}, old="[-3:]")),
    "USAGE_WINDOW": dict(kind="base", today=6, grid=[3, 4, 5, 6, 8, 10, 12, 16], bound="teammate out (vacated > 0)",
                         subs=win({911: 2, 925: 2, 928: 1}, old="[-6:]")),
    "LONG_WINDOW": dict(kind="base", today=16, grid=[8, 10, 12, 16, 20, 24, 32], bound="games this season 1-4",
                        subs=win({895: 1, 914: 1, 925: 1, 933: 1, 958: 1, 1541: 1, 1560: 1}, old="[-16:]")),
    # Blend-only columns: the registered PROXY (Base + the columns as inputs), never adoptable
    "FORM_HL": dict(kind="proxy", today=1, grid=[0.25, 0.5, 0.75, 1, 1.5, 2, 3, 4, 6, 8, INF],
                    bound="games this season 1-4", extras=lambda OM: [f"om_{k}{h}" for k in ("ewp", "ewt", "ewc")
                                                                    for h in OM.FORM_HL],
                    subs=lambda v: [sub(OM_PY, 899, "_ew(pts, hl,", f"_ew(pts, hl * {v!r},"),
                                    sub(OM_PY, 900, "r16], hl,", f"r16], hl * {v!r},"),
                                    sub(OM_PY, 901, "r16], hl,", f"r16], hl * {v!r},")]),
    "VET_YEARS": dict(kind="proxy", today=6, grid=[3, 4, 5, 6, 7, 8, 9, 10, 12], bound="om_yrs >= 5", pos=("WR",),
                      extras=lambda OM: ["px_vet_x"],
                      column=lambda col, pos, v: {"px_vet_x": (col("om_yrs") >= v) * col("om_xpts_cq")}),
    # added by task 1 (registered before any score; see the registry)
    "TREND_L3_WINDOW": dict(kind="base", today=3, grid=[1, 2, 3, 4, 5, 6, 8], bound="om_b_snap_step non-zero",
                            subs=lambda v: [sub(OM_PY, 1040, ">= 3", f">= {v}"),
                                            sub(OM_PY, 1041, "cur[-3:], cur[:-3]", f"cur[-{v}:], cur[:-{v}]")]),
    "HIST_CAPS:miss": dict(kind="base", today=8, grid=[2, 3, 4, 6, 8, 10, 12, 17], bound="om_miss >= 2",
                           subs=lambda v: [sub(OM_PY, 882, "min(miss, 8)", f"min(miss, {v})")]),
    "HIST_CAPS:yrs": dict(kind="base", today=12, grid=[4, 6, 8, 10, 12, 14, 16, 20], bound="om_yrs >= 5",
                          subs=lambda v: [sub(OM_PY, 885, ", 0), 12))", f", 0), {v}))")]),
    "FSG_FORM_WINDOWS:l2": dict(kind="proxy", today=2, grid=[1, 2, 3, 4, 5, 6, 8], bound="om_l2 3+ points from om_shr",
                                extras=lambda OM: ["om_dev2", "om_odev2"], hold=("om_l2",),
                                subs=win({866: 1, 904: 1}, old="[-2:]")),
    "FSG_FORM_WINDOWS:hot": dict(kind="proxy", today=3, grid=[1, 2, 3, 4, 5, 6, 8], bound="|om_hot| equal to the window",
                                 extras=lambda OM: ["om_hot"], subs=win({907: 1}, old="[-3:]")),
    "LEVEL_SHAPES:l4": dict(kind="proxy", today=4, grid=[2, 3, 4, 5, 6, 8, 10], bound="games this season 1-4",
                            extras=lambda OM: ["om_rel", "om_pl_rel"], subs=win({964: 1}, old="[-4:]")),
    "LEVEL_SHAPES:r40": dict(kind="proxy", today=40, grid=[16, 24, 32, 40, 48, 64, 96], bound="om_yrs >= 3",
                             extras=lambda OM: ["om_car"], subs=win({967: 1}, old="[-40:]")),
    "BLEND_WEATHER_CUTS:w15": dict(kind="proxy", today=15, grid=[8, 10, 12, 15, 18, 20, 22, 25], bound="outdoor wind 15+",
                                   extras=lambda OM: ["px_w15_x"],
                                   column=lambda col, pos, v: {"px_w15_x": (col("wind") >= v) * col(
                                       {"RB": "implied", "WR": "om_xpts_cq", "TE": "om_xpts_q"}[pos])}),
}
# Registered ideas this harness cannot vary (no Base row carries their columns): Blend primary and store proxy only.
NOT_HERE = ("FSG_HALF_LIFE", "FSG_LAST_CAREER", "FSG_SCHEME", "FSG_FLAGS", "MATRIX_TEAM4", "BLEND_WEATHER_CUTS:rain")


def vtag(v):
    return "nodecay" if v == INF else f"{v:g}"


def vname(idea, v):
    return f"{idea}={vtag(v)}"


def fname(name):
    return name.replace("/", "_").replace(" ", "_").replace(":", "-")


def parse_value(idea, s):
    g = IDEAS[idea]["grid"] + [IDEAS[idea]["today"]]
    if s in ("nodecay", "inf"):
        return INF
    return next((x for x in g if abs(float(s) - x) < 1e-12), float(s) if "." in s else int(s))


def sh(*a, **k):
    return subprocess.run(a, check=True, text=True, capture_output=True, **k).stdout


# ------------------------------------------------------------------------------------------------ the scratch copy
def copy():
    dirty = sh("git", "-C", str(WT), "status", "--porcelain", "--", "scripts").strip()
    assert not dirty, f"commit scripts/ first: the copy is git archive HEAD\n{dirty}"
    src = OUT / "src"
    if src.exists():
        shutil.rmtree(src)
    src.mkdir(parents=True)
    subprocess.run(f"git -C {WT} archive HEAD scripts | tar -x -C {src}", shell=True, check=True)
    for n in ("data", ".cache", "config.json"):      # read-only inputs; nothing under them is written by a walk
        os.symlink((WT / n).resolve(), src / n)
    (src / "HEAD").write_text(sh("git", "-C", str(WT), "rev-parse", "HEAD"))
    for key, text in LINES.items():
        f, n = key.rsplit(":", 1)
        got = (src / f).read_text().split("\n")
        assert got[int(n) - 1] == text, f"{key} moved: {got[int(n) - 1]!r}"
    print(f"copy at {src} ({(src / 'HEAD').read_text().strip()[:8]}), {len(LINES)} anchor lines checked")


def make_tree(idea, v) -> Path:
    """A hard-linked copy of the scratch tree with the idea's substitutions applied (today's value: none differ)."""
    src, dst = OUT / "src", OUT / "var" / fname(vname(idea, v))
    assert (src / "HEAD").exists(), "run `copy` first"
    if dst.exists():
        shutil.rmtree(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["cp", "-al", str(src), str(dst)], check=True)
    subs = IDEAS[idea].get("subs")
    by_file: dict = {}
    for s in (subs(v) if subs else []):
        by_file.setdefault(s["file"], []).append(s)
    for f, ss in by_file.items():
        lines = (src / f).read_text().split("\n")
        for s in ss:
            want = LINES[f"{f}:{s['line']}"]
            assert lines[s["line"] - 1] == want, f"{f}:{s['line']} is not the registered line"
            assert (src / f).read_text().split("\n").count(want) == 1, f"{f}:{s['line']} matches more than once"
            assert lines[s["line"] - 1].count(s["old"]) == s["count"], f"{f}:{s['line']}: {s['old']!r} x{s['count']}?"
            lines[s["line"] - 1] = lines[s["line"] - 1].replace(s["old"], s["new"])
        tmp = dst / (f + ".new")
        tmp.write_text("\n".join(lines))
        os.replace(tmp, dst / f)                      # a new file: the scratch copy's own is never written through
    return dst


# ------------------------------------------------------------------------------------------------------- the walks
def modules():
    """Stage 11's machinery from THIS tree (a variant tree imports its own patched own_model)."""
    s11 = OUT / f"s11_{label()}"                      # Stage 11's own rows cache, one per tree (no shared writes)
    s11.mkdir(parents=True, exist_ok=True)
    os.environ["STAGE11_OUT"] = str(s11)
    sys.path.insert(0, str(TREE / "scripts"))
    sys.path.insert(0, str(TREE / "scripts" / "dev" / "stage11"))
    import run as S
    assert Path(S.OM.__file__).resolve().parents[1] == TREE, "own_model came from another tree"
    return S


def label():
    return "tree" if TREE == WT else "src" if TREE == OUT / "src" else TREE.name


def base():
    import numpy as np
    S = modules()
    OUT.mkdir(parents=True, exist_ok=True)
    t = time.time()
    R = S.Ctx()                                       # the shared rows cache when its signature matches, else rebuilt
    if label() == "src":                              # the rows every variant reads (today's fields, made once)
        (OUT / "control_rows.json.gz").write_bytes(gzip.compress(json.dumps(R.rows).encode(), 3))
    got = S.E.walk(R.D, R.cols, lambda p: S.OM.FEATURES[p])
    np.save(OUT / f"base_{label()}.npy", got)
    fields = {n: R.cols.col(n) for n in dict.fromkeys(S.OM.NEW_FIELDS)}
    np.savez_compressed(OUT / f"fields_{label()}.npz", **fields)
    print(f"control walked from {label()} ({time.time() - t:.0f}s)", flush=True)


class Ctl:
    """The control's rows, data and columns, read from the saved control rows (never rebuilt in a variant tree)."""
    def __init__(self, S):
        self.rows = json.loads(gzip.decompress((OUT / "control_rows.json.gz").read_bytes()))
        self.D = S.C.Data(self.rows, S.C.opponents())
        self.cols = S.E.Cols(self.D)


def _var(idea, vs, fields_only):
    """Runs inside the variant's own tree."""
    import numpy as np
    S = modules()
    OM, E = S.OM, S.E
    spec, v = IDEAS[idea], parse_value(idea, vs)
    name, t = vname(idea, v), time.time()
    R = Ctl(S)
    ov = S.refields(R, {}) if spec.get("subs") else {}
    for h in spec.get("hold", ()):
        ov.pop(h, None)
    col = lambda n: np.nan_to_num(R.cols.col(n), nan=0.0)  # noqa: E731
    moved = {}
    for p in OM.POSITIONS:
        m = R.D.pos == p
        ch = [n for n in ov if not np.array_equal(np.nan_to_num(ov[n][m], nan=-9e9),
                                                  np.nan_to_num(R.cols.col(n)[m], nan=-9e9))]
        moved[p] = {"inputs": sorted(set(ch) & set(OM.FEATURES[p])), "fields": sorted(ch)}
    out = {"idea": idea, "value": vtag(v), "today": v == spec["today"], "moved": moved, "tree": label()}
    if not fields_only:
        cols = E.Cols.__new__(E.Cols)
        cols.D, cols.clean, cols.cache = R.cols.D, R.cols.clean, dict(R.cols.cache)
        cols.cache.update(ov)
        if spec["kind"] == "base":
            pos = tuple(p for p in OM.POSITIONS if moved[p]["inputs"])
            pred = np.load(OUT / "base_src.npy").copy()
            if pos:
                got = E.walk(R.D, cols, lambda p: OM.FEATURES[p], positions=pos)
                k = np.isin(R.D.pos, pos) & ~np.isnan(got)
                pred[k] = got[k]
        else:                                         # the proxy: Base's inputs plus the idea's columns
            pos, extras = spec.get("pos", PROXY_POS), spec["extras"](OM)
            if spec.get("column"):
                for p in pos:
                    for n, arr in spec["column"](col, p, v).items():
                        cur = cols.cache.get(n, np.zeros(R.D.n))
                        cols.cache[n] = np.where(R.D.pos == p, np.asarray(arr, float), cur)
            pred = E.walk(R.D, cols, lambda p: OM.FEATURES[p] + [x for x in extras if x not in OM.FEATURES[p]],
                          positions=pos)
        np.save(OUT / f"pred_{fname(name)}.npy", pred)
        out["walked"] = list(pos)
    out["seconds"] = round(time.time() - t)
    (OUT / f"moved_{fname(name)}.json").write_text(json.dumps(out))
    print(f"{name}: inputs moved {({p: len(m['inputs']) for p, m in moved.items() if m['inputs']})}, fields "
          f"{sorted({n for m in moved.values() for n in m['fields']})}; "
          f"{'fields only' if fields_only else 'walked ' + str(out['walked'])} ({out['seconds']}s)", flush=True)


def registered(idea):
    import importlib
    sys.path.insert(0, str(WT / "scripts"))
    P = importlib.import_module("protocol")
    return P.Registry(REG).primary(idea.split(":")[0]) is not None


def launch(idea, vs, fields_only=False):
    assert idea in IDEAS, f"{idea}: not varied here ({NOT_HERE}: Blend primary or a store/matrix rebuild)"
    v = parse_value(idea, vs)
    assert fields_only or registered(idea), f"{idea} is not registered: no walk before registration"
    tree = make_tree(idea, v)
    env = dict(os.environ, INSHAPES_OUT=str(OUT), INSHAPES_WT=str(WT), OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    cmd = [sys.executable, str(tree / "scripts" / "dev" / "inshapes" / "run.py"), "_var", idea, vtag(v)]
    return subprocess.Popen(cmd + (["--fields-only"] if fields_only else []), env=env), tree


def pool(jobs, fields_only=False):
    """jobs: [(idea, value string)], INSHAPES_PROCS at a time (default 3); each variant tree is removed when done."""
    n, live, todo = int(os.environ.get("INSHAPES_PROCS", "3")), [], list(jobs)
    while todo or live:
        while todo and len(live) < n:
            i, v = todo.pop(0)
            live.append(launch(i, v, fields_only))
        time.sleep(2)
        for p, tree in list(live):
            if p.poll() is not None:
                live.remove((p, tree))
                shutil.rmtree(tree, ignore_errors=True)
                if p.returncode:
                    print(f"FAILED: {tree.name} (exit {p.returncode})", flush=True)


def mutate(ideas):
    """Acceptance 3: for each idea one non-today grid value moves at least one om_* field; today's moves none."""
    ideas = ideas or [i for i, s in IDEAS.items() if s.get("subs")]
    jobs = []
    for i in ideas:
        g = IDEAS[i]["grid"]
        other = g[g.index(IDEAS[i]["today"]) + 1] if g.index(IDEAS[i]["today"]) + 1 < len(g) else g[0]
        jobs += [(i, vtag(other)), (i, vtag(IDEAS[i]["today"]))]
    pool(jobs, fields_only=True)
    res, ok = {}, True
    for i, v in jobs:
        d = json.loads((OUT / f"moved_{fname(i + '=' + v)}.json").read_text())
        nf = sorted({n for m in d["moved"].values() for n in m["fields"]})
        ni = {p: m["inputs"] for p, m in d["moved"].items() if m["inputs"]}
        good = (not nf) if d["today"] else bool(nf)
        ok &= good
        res[f"{i}={v}"] = {"today": d["today"], "fields_moved": nf, "base_inputs_moved": ni, "ok": good}
        print(f"{'ok  ' if good else 'FAIL'} {i}={v}{' (today)' if d['today'] else ''}: fields {nf or 'none'}; "
              f"Base inputs {ni or 'none'}")
    (OUT / "mutation.json").write_text(json.dumps(res, indent=1))
    print("mutation check:", "PASS" if ok else "FAIL")


def same():
    """Acceptance 2: the unpatched scratch copy against the in-tree control, and the control against itself."""
    import numpy as np
    S = modules()
    R = Ctl(S)
    D, a, b = R.D, np.load(OUT / "base_tree.npy"), np.load(OUT / "base_src.npy")
    fa, fb = np.load(OUT / "fields_tree.npz"), np.load(OUT / "fields_src.npz")
    fdiff = max(float(np.nanmax(np.abs(np.nan_to_num(fa[n]) - np.nan_to_num(fb[n])))) for n in fa.files)
    print(f"om_* fields, tree v scratch copy: largest difference {fdiff:.6f} over {len(fa.files)} fields")
    out = {"fields_max_diff": fdiff, "positions": {}, "rows": {}}
    zero = S.E.by_pos_season(D, b, b)
    for p in S.OM.POSITIONS:
        m = D.graded & (D.pos == p) & ~np.isnan(a) & ~np.isnan(b)
        nan_same = bool(np.array_equal(np.isnan(a[D.pos == p]), np.isnan(b[D.pos == p])))
        d = float(np.abs(a[m] - b[m]).max()) if m.any() else 0.0
        per = {int(y): int((m & (D.season == y)).sum()) for y in S.E.TARGETS}
        z = zero[p]["pooled"]
        out["positions"][p] = {"max_diff": d, "same_rows": nan_same, "mae": float(np.abs(b[m] - D.actual[m]).mean()),
                               "self_gain": z.get("gain"), "self_z": z.get("z")}
        out["rows"][p] = per
        print(f"{p}: tree v copy difference {d:.6f} (same rows: {nan_same}); control v itself gain "
              f"{z.get('gain')} z {z.get('z')}; rows {sum(per.values())} " + " ".join(f"{y}:{n}" for y, n in per.items()))
    (OUT / "same.json").write_text(json.dumps(out, indent=1))
    ok = fdiff == 0 and all(v["max_diff"] == 0 and v["same_rows"] and not v["self_gain"] for v in out["positions"].values())
    print("control check:", "PASS" if ok else "FAIL")


def fam(idea, pos):
    """Task 2's readings: scripts/dev/r4/cells.py's Fam (curve, nested pick, plateau, bootstrap) over this idea's saved
    walks. A proxy idea's control is its own today-value walk; a base idea's is base_src.npy."""
    os.environ["R4_OUT"] = str(OUT)
    sys.path.insert(0, str(WT / "scripts" / "dev" / "r4"))
    sys.path.insert(0, str(WT / "scripts" / "dev" / "stage11"))
    sys.path.insert(0, str(WT / "scripts"))
    import numpy as np
    import cells as CL
    R4, spec = CL.R4, IDEAS[idea]
    R4.TODAY[idea] = spec["today"]
    (R4.PROXY if spec["kind"] == "proxy" else R4.GRIDS)[idea] = list(spec["grid"])
    orig = R4.vname
    R4.vname = lambda f, v: (vname(f, v).replace(":", "-"), {}) if f in IDEAS else orig(f, v)
    R = Ctl(CL.S)
    _, cl = np.unique(R.D.cluster, return_inverse=True)
    ctx = {"D": R.D, "base": np.load(OUT / "base_src.npy"), "cl": cl, "cols": R.cols}
    return CL.Fam(ctx, idea, pos), ctx, CL


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "copy":
        return copy()
    if cmd == "base":
        return base()
    if cmd == "same":
        return same()
    if cmd == "_var":
        return _var(args[0], args[1], "--fields-only" in args)
    if cmd == "mutate":
        return mutate(args)
    if cmd == "var":
        return pool([(args[0], v) for v in args[1:]])
    if cmd == "grid":
        jobs = [(i, vtag(v)) for i in args for v in IDEAS[i]["grid"]
                if (v != IDEAS[i]["today"] or IDEAS[i]["kind"] == "proxy")
                and not (OUT / f"pred_{fname(vname(i, v))}.npy").exists()]
        return pool(jobs)
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
