"""Change events 2020-26 and the Chargers facts (offline). python scripts/dev/coach_change/cc_events.py"""
from __future__ import annotations

import json
from collections import Counter

import cc_common as CC


def main():
    R = CC.Regimes()
    out = {}
    for kind in ("opc", "hc"):
        ev = R.events(kind)
        out[kind] = ev
        print(f"\n## in-season {kind} changes, played games {CC.FIRST}-{CC.LAST}: {len(ev)}"
              f" (reverted fill-ins {sum(e['reverted'] for e in ev)})")
        print("by season:", dict(sorted(Counter(e["season"] for e in ev).items())))
        for e in ev:
            tag = ("+HC" if kind == "opc" and e["with_hc"] else "") + (" (fill-in)" if e["reverted"] else " (back)" if e["back"] else "")
            print(f"  {e['season']} wk {e['week']:2d} {e['team']:3s} {e['old']} -> {e['new']}  games after {e['games_after']}{tag}")
        off = R.offseason(kind)
        print(f"off-season {kind} changes (team-seasons): {len(off)}", dict(sorted(Counter(s for s, _ in off).items())))
    opc = [e for e in out["opc"] if not e["reverted"] and not e["back"]]
    print("\nlasting opc changes:", len(opc), "| with the head coach:", sum(e["with_hc"] for e in opc),
          "| caller only:", sum(not e["with_hc"] for e in opc),
          "| team-games after (2nd game on):", sum(e["games_after"] - 1 for e in opc))
    hc_only = [e for e in out["hc"] if not e["with_opc"]]
    print("hc changes with the same play caller:", len(hc_only))
    # back-fill evidence: the two dated copies
    old, new = CC.callers(CC.LIST_OLD), CC.callers(CC.LIST)
    diff = [(s, t, w, a["opc_name"], b["opc_name"]) for (s, t), v in new.items() for (w, b) in v
            for (w2, a) in old.get((s, t), []) if w2 == w and (a["opc"] != b["opc"] or a["hc"] != b["hc"])]
    print("\nrows that differ between the 8 Dec and 14 Dec copies:", len(diff))
    for d in diff:
        print("  ", d)
    print("\nLAC 2026:")
    for w, r in new[(2026, "LAC")]:
        g = R.played.get((2026, w, "LAC"))
        sc = ""
        if g:
            me, op = (g["home_score"], g["away_score"]) if g["side"] == "home" else (g["away_score"], g["home_score"])
            sc = f"{me}-{op} QB {g[g['side'] + '_qb_name']}"
        print(f"  wk {w:2d} {r['opc_name']:14s} HC {r['hc_name']:12s} {sc}")
    (CC.WORK / "events.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
