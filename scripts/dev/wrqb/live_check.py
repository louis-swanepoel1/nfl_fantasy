"""WR QB-change lean on a saved live build's rows (offline, standard library). reports/research_wr_qb_lean.md.

    python3 scripts/dev/wrqb/live_check.py COPY.json [--names PLAYERS.json]

COPY: a live build's private member copy (.cache/blend_live_<season>_<week>.json: each row's members "m", champion
mean "cm" and kept fields "x"). Each WR/TE row of each kind is finished (blend_live.finish) with main's export, once
with blend_model.QB_LEAN_POS as on main before this change (("TE",)) and once as now; prints the movers.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import blend_live as BL  # noqa: E402
import blend_model as BM  # noqa: E402


def main(path, names=None):
    d = json.loads(Path(path).read_text())
    nm = json.loads(Path(names).read_text()) if names else {}
    models = {p: BM.load(BM.model_path(p), build=None) for p in ("WR", "TE")}
    now = BM.QB_LEAN_POS
    for kind in ("this", "next"):
        for pos, m in models.items():
            moved = []
            n = 0
            for pid, e in (d.get(kind) or {}).items():
                if e.get("pos") != pos:
                    continue
                n += 1
                BM.QB_LEAN_POS = ("TE",)
                a = BL.finish(m, e["m"], e.get("cm"), e.get("x") or {}, kind)
                BM.QB_LEAN_POS = now
                b = BL.finish(m, e["m"], e.get("cm"), e.get("x") or {}, kind)
                if a and b and abs(b["median"] - a["median"]) > 1e-9:
                    moved.append((b["median"] - a["median"], pid, a["median"], b["median"], e["m"].get("champ"),
                                  e["x"]))
            moved.sort(key=lambda t: -abs(t[0]))
            big = sum(1 for t in moved if abs(t[0]) > 0.5)
            print(f"{kind} {pos}: rows {n}, moved {len(moved)}, > 0.5 {big}, > 1 {sum(1 for t in moved if abs(t[0]) > 1)}"
                  + (f", largest {moved[0][0]:+.2f}" if moved else ""))
            for dlt, pid, a, b, ch, x in moved[:8]:
                print(f"  {nm.get(pid, pid)}: {a:.2f} -> {b:.2f} (own_model {ch}; delta {x.get('qb_good_delta')}, "
                      f"swap {x.get('q_swap')}, new QB {x.get('om_newqb')})")


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[2] if len(a) > 2 and a[1] == "--names" else None)
