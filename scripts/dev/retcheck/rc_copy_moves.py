"""Return lean, independent full check: one private member copy re-finished with the switch off and on (standard
library). reports/return_lean_full_check.md, section 3.

    python3 scripts/dev/retcheck/rc_copy_moves.py COPY.json TREE MODELS
"""
import json
import sys
from collections import Counter
from pathlib import Path

COPY, TREE, MODELS = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
sys.path.insert(0, str(TREE / "scripts"))
import blend_live as BL  # noqa: E402
import blend_model as BM  # noqa: E402


def fin(model, e, on):
    BM.RET_LEAN_POS = ("WR",) if on else ()
    try:
        return BL.finish(model, dict(e["m"]), e.get("cm"), e.get("x") or {}, "this")
    finally:
        BM.RET_LEAN_POS = ()


def main():
    d = json.loads(COPY.read_text())
    sp = json.loads((TREE / ".cache" / "sleeper_players.json").read_text())
    model = BM.load(MODELS / "blend_WR", build=None)
    rows, rec = [], Counter()
    for s, e in d["this"].items():
        if e.get("pos") != "WR" or "m" not in e:
            continue
        a, b = fin(model, e, False), fin(model, e, True)
        if not a or not b:
            continue
        rec[b["recipe"]] += 1
        assert abs(a["median_raw"] - b["median_raw"]) < 1e-12
        if abs(b["median"] - a["median"]) > 1e-9:
            rows.append((b["median"] - a["median"], sp.get(s, {}).get("full_name", s), e["x"].get("om_ret"), a["lean"], b["lean"],
                         a["median_raw"], e["m"]["champ"], a["median"], b["median"], b["recipe"], e["m"].get("R3m")))
    print(f"copy saved {d['saved_at']}; WR rows {sum(rec.values())}; recipes {dict(rec)}; rows the return lean moves {len(rows)} "
          f"(up {sum(1 for r in rows if r[0] > 0)}, down {sum(1 for r in rows if r[0] < 0)}; over 0.5 points "
          f"{sum(1 for r in rows if abs(r[0]) > 0.5)}, over 1 {sum(1 for r in rows if abs(r[0]) > 1)}; mean change "
          f"{sum(r[0] for r in rows) / max(len(rows), 1):+.2f})")
    for name, sel in (("ranked recipe (R3+s)", [r for r in rows if r[9].startswith("R3")]), ("rank-free recipe (E4+s)", [r for r in rows if r[9].startswith("E4")])):
        if sel:
            print(f"  {name}: moved {len(sel)}, up {sum(1 for r in sel if r[0] > 0)}, down {sum(1 for r in sel if r[0] < 0)}, mean change {sum(r[0] for r in sel) / len(sel):+.2f}; "
                  f"om_ret 2.67+: {sum(1 for r in sel if r[2] >= 40 / 15)} rows, mean change {sum(r[0] for r in sel if r[2] >= 40 / 15) / max(sum(1 for r in sel if r[2] >= 40 / 15), 1):+.2f}")
    rows.sort(key=lambda r: -abs(r[0]))
    print("\n| Largest moves | om_ret | Lean off -> on | Unleaned | Rank member | Champion | Served off -> on | Recipe |\n|---|---|---|---|---|---|---|---|")
    for dlt, nm, r, l0, l1, raw, ch, a, b, rc, r3 in rows[:12]:
        print(f"| {nm} | {r:.2f} | {l0:.2f} -> {l1:.2f} | {raw:.2f} | {'' if r3 is None else format(r3, '.2f')} | {ch:.2f} | {a:.2f} -> {b:.2f} ({dlt:+.2f}) | {rc} |")


if __name__ == "__main__":
    main()
