#!/usr/bin/env python3
"""integrate_eval.py: the integrated weekly evaluation for reports/registry/season_guard_integrate_20261225.jsonl
(primary `integrated_parity_Hoff20_HRB`, diagnostics control_off_equals_on and remembered_AB_2025's state side).
Standard library only: run it with numpy hidden (PYTHONPATH=<a numpy.py that raises ImportError>).

    integrate_eval.py primary OFF_WF OFF_MAT ON_WF ON_MAT OUT   # guard_eval per season 2021-26 (2026 through Week 15)
    integrate_eval.py control OFF_WF OFF_MAT OUT                # on = off = the off file: z 0, points 0, no flag

Each writes OUT/season_guard_state.json and OUT/rb_share_split/pairs_<season>.json.gz through train_weekly.guard_eval
(which calls season_guard.update; the rule is data/season_guard.json's entry), then reads the state back with
season_guard.load_merged(state, data/season_guard.json) and prints one JSON line: per season the path read back,
the state words, the warnings. The off file must carry the off arm's tag (train_weekly.guard_tag_files); for the
control a tagged copy is used as both arms' file is refused, so the on side is an untagged copy of the same bytes.
"""
import gzip
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
ROOT = SCRIPTS.parent
for p in (SCRIPTS, SCRIPTS / "dev"):
    sys.path.insert(0, str(p))

import season_guard as SG  # noqa: E402
import train_weekly as TW  # noqa: E402

THROUGH = {2021: 18, 2022: 18, 2023: 18, 2024: 18, 2025: 18, 2026: 15}
CONFIG = ROOT / "data" / "season_guard.json"


def words(obj, acc=None):
    """Every key and string value in a JSON document (for the vocabulary check)."""
    acc = set() if acc is None else acc
    if isinstance(obj, dict):
        for k, v in obj.items():
            acc.add(k)
            words(v, acc)
    elif isinstance(obj, list):
        for v in obj:
            words(v, acc)
    elif isinstance(obj, str):
        acc.add(obj)
    return acc


def run(off_wf, off_mat, on_wf, on_mat, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    sf = out / "season_guard_state.json"
    if sf.exists():
        sf.unlink()
    for s, w in THROUGH.items():
        TW.guard_eval(s, w, on_wf=Path(on_wf), off_wf=Path(off_wf), on_mat=Path(on_mat), off_mat=Path(off_mat),
                      out=out, config=CONFIG)
    doc, warns = SG.load_merged(sf, CONFIG)
    entry = next(e for e in doc["changes"] if e.get("id") == TW.GUARD_ID)
    raw = json.loads(sf.read_text())
    w = words(raw)
    seasons = {}
    for s in THROUGH:
        st = entry["seasons"][str(s)]
        pairs = json.loads(gzip.decompress((out / TW.GUARD_ID / f"pairs_{s}.json.gz").read_bytes()))
        seasons[s] = {"state": st["state"], "flag_after_week": st["flag_after_week"],
                      "weeks_graded": st["weeks_graded"], "path": st["path"], "pair_rows": len(pairs["rows"]),
                      "through_week": st.get("through_week")}
    return {"state_file": str(sf), "warnings": warns, "state_words": sorted(x for x in w if x in SG.STATES),
            "forbidden_words": sorted(x for x in w if x in ("on", "off", "off_after_week")),
            "has_flag_after_week": "flag_after_week" in w, "seasons": seasons}


def control_copy(off_wf, out):
    """An untagged copy of the off file's bytes (the on side of the control)."""
    st = json.loads(gzip.decompress(Path(off_wf).read_bytes()))
    st.pop("guard_off", None)
    f = Path(out) / "on_copy" / "RB.json.gz"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(gzip.compress(json.dumps(st, sort_keys=True, separators=(",", ":")).encode(), mtime=0))
    return f


def main(a):
    try:
        import numpy  # noqa: F401
        raise SystemExit("numpy is importable: run with numpy hidden")
    except ImportError:
        pass
    if a[0] == "primary":
        res = run(a[1], a[2], a[3], a[4], a[5])
    elif a[0] == "control":
        res = run(a[1], a[2], control_copy(a[1], a[3]), a[2], a[3])
    else:
        raise SystemExit(__doc__)
    print(json.dumps(res))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
