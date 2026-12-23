"""QB and K in-doubt flags on a saved full board (the ledger's week file), before and after the layer. Standard
library. Level is read from the frame (played one of his last two weeks; QB top 12 on points a game).

    python scripts/dev/qbkcalib/board.py <ledger week json> <out folder>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import play_calib as PC  # noqa: E402
import status as AV  # noqa: E402


def main():
    led = json.loads(Path(sys.argv[1]).read_text())
    outp = Path(sys.argv[2])
    A = json.loads((outp / "frame.json").read_text())
    s, w = led["season"], led["week"]
    act = {r["id"] for r in A if r["s"] == s and r["w"] in (w - 1, w - 2) and r["y"]}
    last = max(r["w"] for r in A if r["s"] == s)
    rec = {r["id"]: r["v"] for r in A if r["s"] == s and r["w"] == last and r["pos"] == "QB" and r["v"] is not None}
    top = set(sorted((i for i in rec if i in act), key=lambda i: (-rec[i], i))[:12])
    d = json.loads(PC.QBK_PARAMS_PATH.read_text())
    coef = {**d.get("not_served", {}), **d["coef"]}
    served = set(d["coef"])
    rows = []
    for pid, p in led["league"].items():
        if p.get("pos") not in ("QB", "K") or p.get("frozen"):
            continue
        m = p.get("matrix") or {}
        st, pp = m.get("status"), p.get("p_play")
        if pp is None:
            continue
        hurt = m.get("p_basis") == "hurt"
        q = pp if hurt or st == PC.OFF_REPORT else PC.chance_qbk(float(pp), pid in act, pid in top, AV.category(st) != AV.HEALTHY, coef[p["pos"]])
        rows.append({"pos": p["pos"], "name": p.get("name"), "team": p.get("team"), "roster": p.get("roster"), "status": st,
                     "p": pp, "q": round(q, 3), "served": p["pos"] in served, "active": pid in act, "top": pid in top,
                     "before": AV.in_doubt(st, pp, hurt), "after": AV.in_doubt(st, q, hurt),
                     "slight_before": AV.slight_doubt(st, pp, hurt, False), "slight_after": AV.slight_doubt(st, q, hurt, False)})
    rows.sort(key=lambda r: (r["pos"], -r["p"]))
    print("week", w, "built", led.get("last_build"), "matrix keys", sorted((next(iter(led["league"].values())).get("matrix") or {}).keys())[:30])
    for r in rows:
        print(r)
    for pos in ("QB", "K"):
        rs = [r for r in rows if r["pos"] == pos]
        print(pos, "rows", len(rs), "in doubt before", sum(r["before"] for r in rs), "after", sum(r["after"] for r in rs),
              "unlisted in doubt before", sum(r["before"] and not r["status"] for r in rs), "after", sum(r["after"] and not r["status"] for r in rs),
              "(layer served)" if pos in served else "(layer NOT served: hypothetical)")
    (outp / "board_flags.json").write_text(json.dumps({"week": w, "built": led.get("last_build"), "rows": rows}, indent=1))


if __name__ == "__main__":
    main()
