"""QB stat-line constants, task 2 part B: qb_quality's five (job 4b; reports/derivation_protocol.md).

    python scripts/dev/qbstat/quality.py capture [s ...]   # the inputs of every qb_quality.factors call, 2020-26 (one Universe)
    python scripts/dev/qbstat/quality.py remake            # the stored fields re-made under every grid value (no Universe)
    python scripts/dev/qbstat/quality.py score [CONST ...] # Base RB/WR/TE refitted, nested, verdict, Registry.record
    python scripts/dev/qbstat/quality.py own               # PPT_EFFECT, TEAM_TGT_SLOPE and the index on their own outcomes

Research only: reads .cache, writes under QBSTAT_OUT and the registry. A constant is set on the module (or passed to
QBQuality: SEASON_DECAY is a constructor default, bound when the module is imported) in this process; no module is
edited. Grids, specs and the registry lines: t2.py."""
from __future__ import annotations

import gzip
import json
import pickle
import sys
import time
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import walk as W  # noqa: E402

CAP = W.OUT / "qq_capture"
FIELDS = ("qb_good", "qb_good_delta", "qb_good_pts", "qb_vol_pts", "qb_up", "qb_up_pts")
POS = ("RB", "WR", "TE")


# ---------------------------------------------------------------------------
# capture: what matrix.week_rows hands qb_quality.factors for every skill row (window, targets, ppt, share)
# ---------------------------------------------------------------------------
def capture(seasons):
    import build_rows as BR
    import matrix as M
    import qb_context
    import qb_quality as Q
    Wd, first, upto = W.WINDOWS["six"]
    U = BR.Builder(Wd, first, upto).U
    CAP.mkdir(parents=True, exist_ok=True)
    real = Q.factors
    rec = []

    def spy(U_, s, w, row, window=None, targets=None, ppt=None):
        out = real(U_, s, w, row, window=window, targets=targets, ppt=ppt)
        if row.get("pos") != "QB":
            g = sys._getframe(1).f_locals.get("gsis")
            rec.append({"s": s, "w": w, "gsis": g, "pos": row["pos"], "team": row["team"],
                        "exp_targets": row.get("exp_targets"), "share": row.get("share"),
                        "window": [list(x) for x in (window or [])], "targets": list(targets or []), "ppt": ppt,
                        "out": {k: out.get(k) for k in FIELDS}})
        return out
    Q.factors = spy
    ctx = qb_context.context_for(U)
    qq = Q.quality_for(U)
    if not (CAP / "games.pkl").exists():
        (CAP / "games.pkl").write_bytes(pickle.dumps({"games": qq.games, "draft": qq.draft}))
    for s in seasons:
        t = time.time()
        rec.clear()
        st = {}
        for w in BR.weeks_of(s):
            M.week_rows(U, s, w)
            for k in ctx.kickoffs:
                if k[0] == s and k[1] == w:
                    e = ctx.expected_starter(k[2], s, w)[0]
                    hist = ctx.team_history(k[2], s, w, 1)
                    last = ctx.game_starter(hist[0][0], hist[0][1], k[2]) if hist else None
                    st[f"{w}|{k[2]}"] = [e, bool(e and last is not None and last != e)]
            W.log(s, w, len(rec), f"{time.time() - t:.0f}s")
        (CAP / f"cap_{s}.json.gz").write_bytes(gzip.compress(json.dumps({"rows": rec, "starters": st}).encode(), 5))
    Q.factors = real


def load_capture():
    rows, st = [], {}
    for s in range(2020, 2027):
        d = json.loads(gzip.decompress((CAP / f"cap_{s}.json.gz").read_bytes()))
        rows += d["rows"]
        st.update({f"{s}|{k}": v for k, v in d["starters"].items()})
    return rows, st


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "capture":
        capture([int(a) for a in args] or list(range(2020, 2027)))
    else:
        import quality2
        quality2.main(cmd, args)
