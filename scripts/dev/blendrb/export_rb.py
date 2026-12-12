"""blendrb round: RB's export as of (s, w) from the rebuilt walk-forward file (offline; numpy, LightGBM).
train_blend.fit with full guards on the matrix with RB's derived inputs (.cache/blend/rb/mat3, WR/TE as PR 66) and
the rebuilt file (.cache/blend/rb/wf3), written by train_blend.write to OUT_DIR/blend_RB/ (default data/models).
    .cache/venv/bin/python scripts/dev/blendrb/export_rb.py S W [OUT_DIR]"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "dev" / "bakeoff")]
RB = ROOT / ".cache" / "blend" / "rb"


def main(s, w, out=None):
    import blend_model as BM
    import train_blend as TB
    I = TB.Inputs("RB", root=RB / "mat3", wf_dir=RB / "wf3")
    exp, tm = TB.fit("RB", s, w, I=I)
    p = TB.write(exp, BM.model_path("RB", out or TB.MODELS))
    cols = set(exp["columns"])
    g = json.dumps(((exp.get("guards") or {}).get("inputs") or {}).get("cols", {}))  # not `events`: column names only
    l2 = {c[0] if isinstance(c, list) else c: c for c in exp["members"]["L2"]["cols"]}
    l3 = {c[0] if isinstance(c, list) else c: c for c in exp["members"]["L3"]["cols"]}
    print(json.dumps({"path": str(p), "fit_s": tm, "penalty": exp["members"]["L2"]["fit"]["params"].get("penalty"),
                      "extra_in_export": [c for c in BM.INPUT_EXTRA["RB"] if c in cols],
                      "extra_missing": [c for c in BM.INPUT_EXTRA["RB"] if c not in cols],
                      "in_L2": {c: l2[c][-1] for c in BM.INPUT_EXTRA["RB"] if c in l2},
                      "in_L3": {c: l3[c][-1] for c in BM.INPUT_EXTRA["RB"] if c in l3},
                      "extra_in_guards": [c for c in BM.INPUT_EXTRA["RB"] if f'"{c}"' in g]}))


if __name__ == "__main__":
    a = sys.argv[1:]
    main(int(a[0]), int(a[1]), a[2] if len(a) > 2 else None)
