"""Return lean, independent full check: what the offline live replays show (standard library).
reports/return_lean_full_check.md, section 3.

    python3 scripts/dev/retcheck/rc_replay_check.py OUT TREE MODELS

OUT: replay.sh's WORK/out (full_off, full_on, fast_off, fast_on). TREE: the checkout (its scripts are imported).
MODELS: the training branch's models/ folder the replays served.

1. The private member copy of the switch-on full build: every WR row of this week carries om_ret in its kept fields;
   next week's rows are finished without it. Each row is re-finished here (blend_live.finish) with the switch off and
   on: the copies of the two builds hold the same members, and only rows with a return history move.
2. The fast build (same cache, same clock) serves the same WR numbers as the full build, switch on.
3. The output guard reads median_raw: it is the same number with the switch off and on.
4. The ledger entry of a leaned player records the lean weight and the number before it.
5. The 12 boards, off against on: every player whose number changed is a WR whose return lean rose.
"""
from __future__ import annotations

import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

OUT, TREE, MODELS = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
sys.path.insert(0, str(TREE / "scripts"))
import blend_live as BL  # noqa: E402
import blend_model as BM  # noqa: E402

NUM = ("healthy_pts", "mean_pts", "exp_pts")


def fin(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def copy_of(d):
    f = sorted(Path(d).glob("blend_live_2026_*.json"))[-1]
    return json.loads(f.read_text()), f.name


def finish(model, e, kind, on):
    if "m" not in e:               # a row kept without member numbers (none this week's)
        return None
    keep = BM.RET_LEAN_POS
    BM.RET_LEAN_POS = ("WR",) if on else ()
    try:
        return BL.finish(model, dict(e["m"]), e.get("cm"), e.get("x") or {}, kind)
    finally:
        BM.RET_LEAN_POS = keep


def players_of(board):
    """{id: player dict} for every dict in the board that looks like a player row (id, pos and a number)."""
    out = defaultdict(list)

    def walk(x, path):
        if isinstance(x, dict):
            if "id" in x and "pos" in x and any(k in x for k in NUM):
                out[str(x["id"])].append((path, x))
            for k, v in x.items():
                walk(v, f"{path}.{k}")
        elif isinstance(x, list):
            for i, v in enumerate(x):
                walk(v, f"{path}[{i}]")
    walk(board, "")
    return out


def main():
    names = {}
    try:
        sp = json.loads((TREE / ".cache" / "sleeper_players.json").read_text())
        names = {k: (v.get("full_name") or k) for k, v in sp.items() if isinstance(v, dict)}
    except Exception:  # noqa: BLE001
        pass
    model = BM.load(MODELS / "blend_WR", build=None)      # the export folder (members beside export.json)
    c_on, f_on = copy_of(OUT / "full_on")
    c_off, _ = copy_of(OUT / "full_off")
    print(f"### Private copies: {f_on}, saved {c_on['saved_at']} (on) / {c_off['saved_at']} (off); positions {c_on['pos']}; "
          f"WR members {sorted(next(e for e in c_on['this'].values() if e.get('pos') == 'WR')['m'])}\n")
    # 1. rows carry om_ret; members equal across the builds
    wr = {s: e for s, e in c_on["this"].items() if e.get("pos") == "WR"}
    with_key = sum(1 for e in wr.values() if "om_ret" in (e.get("x") or {}))
    finite = sum(1 for e in wr.values() if fin((e.get("x") or {}).get("om_ret")))
    pos_ret = {s for s, e in wr.items() if fin(e["x"].get("om_ret")) and e["x"]["om_ret"] > 0}
    same_m = sum(1 for s, e in wr.items() if s in c_off["this"] and c_off["this"][s]["m"] == e["m"] and c_off["this"][s]["x"] == e["x"])
    recipes = Counter()
    moved, rows = [], []
    for s, e in wr.items():
        a, b = finish(model, e, "this", False), finish(model, e, "this", True)
        if not a or not b:
            continue
        recipes[b["recipe"]] += 1
        x = e["x"]
        w_ret = 0.5 * min(max(x.get("om_ret") or 0.0, 0.0) / (40 / 15), 1.0)
        assert abs(b["median_raw"] - a["median_raw"]) < 1e-12, "the lean changed the unleaned number"
        assert b["lean"] >= a["lean"] - 1e-12 and abs(b["lean"] - max(a["lean"], w_ret)) < 1e-9, (s, a["lean"], b["lean"], w_ret)
        want = max((1 - b["lean"]) * b["median_raw"] + b["lean"] * e["m"]["champ"], 0.0) if b["lean"] else b["median_raw"]
        assert abs(b["median"] - want) < 1e-9
        if abs(b["median"] - a["median"]) > 1e-9:
            moved.append(s)
            rows.append((b["median"] - a["median"], s, x.get("om_ret"), a["lean"], b["lean"], a["median_raw"], e["m"]["champ"], a["median"], b["median"], b["recipe"]))
    assert set(moved) <= pos_ret
    nx = {s: e for s, e in c_on["next"].items() if e.get("pos") == "WR"}
    nx_moved = sum(1 for e in nx.values() if (lambda a, b: a and b and abs(a["median"] - b["median"]) > 1e-9)(finish(model, e, "next", False), finish(model, e, "next", True)))
    nt = {s: e for s, e in c_on["neutral"].items() if e.get("pos") == "WR"}
    nt_moved = sum(1 for e in nt.values() if (lambda a, b: a and b and abs(a["median"] - b["median"]) > 1e-9)(finish(model, e, "neutral", False), finish(model, e, "neutral", True)))
    print("| Check on the switch-on full build's copy | Result |\n|---|---|")
    print(f"| WR rows this week | {len(wr)} |")
    print(f"| ... whose kept fields hold the om_ret key / a finite om_ret / om_ret > 0 | {with_key} / {finite} / {len(pos_ret)} |")
    print(f"| ... with the same members and kept fields in the switch-off build's copy | {same_m} of {len(wr)} |")
    print(f"| Recipes served | {dict(recipes)} |")
    print(f"| Rows the return lean moves (re-finished off against on) | {len(moved)}: over 0.5 points {sum(1 for r in rows if abs(r[0]) > 0.5)}, over 1 {sum(1 for r in rows if abs(r[0]) > 1)} |")
    print(f"| median_raw the same off and on; lean = max(off's weight, 0.5 x clip(om_ret / 2.67)); median = the blend of median_raw and the champion | every row (asserted) |")
    print(f"| Next week's WR rows moved / neutral-game rows moved | {nx_moved} of {len(nx)} / {nt_moved} of {len(nt)} |")
    print()
    rows.sort(key=lambda r: -abs(r[0]))
    print("| Largest moves | om_ret | Lean off -> on | Unleaned | Champion | Served off -> on | Recipe |\n|---|---|---|---|---|---|---|")
    for d, s, r, l0, l1, raw, ch, a, b, rec in rows[:12]:
        print(f"| {names.get(s, s)} | {r:.2f} | {l0:.2f} -> {l1:.2f} | {raw:.2f} | {ch:.2f} | {a:.2f} -> {b:.2f} ({d:+.2f}) | {rec} |")
    print()

    # 2. the fast build
    cf, _ = copy_of(OUT / "fast_on")
    wf = {s: e for s, e in cf["this"].items() if e.get("pos") == "WR"}
    keyed = sum(1 for e in wf.values() if "om_ret" in (e.get("x") or {}))
    dm, dx, dr, n = 0.0, 0, 0.0, 0
    for s, e in wf.items():
        if s not in wr:
            continue
        n += 1
        a, b = finish(model, wr[s], "this", True), finish(model, e, "this", True)
        dm = max(dm, abs(a["median"] - b["median"]))
        dr = max(dr, abs((e["x"].get("om_ret") or 0) - (wr[s]["x"].get("om_ret") or 0)))
        dx += e["x"].get("om_ret") != wr[s]["x"].get("om_ret")
    b_full = json.loads((OUT / "full_on" / "board.json").read_text())
    b_fast = json.loads((OUT / "fast_on" / "board.json").read_text())
    pf, pq = players_of(b_full), players_of(b_fast)
    diff = [(s, pf[s][0][1].get("healthy_pts"), pq[s][0][1].get("healthy_pts")) for s in pf
            if s in pq and pf[s][0][1].get("pos") == "WR" and pf[s][0][1].get("healthy_pts") != pq[s][0][1].get("healthy_pts")]
    nwr = sum(1 for s in pf if s in pq and pf[s][0][1].get("pos") == "WR")
    print("| Fast build after the full build (same cache and clock, switch on) | Result |\n|---|---|")
    print(f"| WR rows rebuilt this week / with the om_ret key | {len(wf)} / {keyed} |")
    print(f"| Rows also in the full build: largest difference in om_ret / in the served number | {n}: {dr:.2e} ({dx} rows differ) / {dm:.2e} |")
    print(f"| Owner's board, WR players: healthy_pts differing between the fast and the full build | {len(diff)} of {nwr} |")
    print()

    # 3. the output guard, from the build logs ("model blend: {...}", build_board's summary line)
    print("| Output guard (build log) | Switch off | Switch on |\n|---|---|---|")
    sm = {}
    for side in ("off", "on"):
        log = (OUT / f"full_{side}" / "build.log").read_text(errors="replace").splitlines()
        ln = next((x for x in log if x.startswith("model blend: ")), None)
        sm[side] = json.loads(ln[13:]) if ln else {}
    for key in sorted(set(sm["off"].get("output_guard", {})) | set(sm["on"].get("output_guard", {}))):
        print(f"| {key} | {json.dumps(sm['off'].get('output_guard', {}).get(key))} | {json.dumps(sm['on'].get('output_guard', {}).get(key))} |")
    for key in ("positions", "fast", "recipes", "counts", "fallback", "why"):
        print(f"| {key} | {json.dumps(sm['off'].get(key))[:300]} | {json.dumps(sm['on'].get(key))[:300]} |")
    print()

    # 4. the ledger
    for side in ("off", "on"):
        f = OUT / f"full_{side}" / "ledger_week_14.json"
        if not f.exists():
            print(f"ledger ({side}): no week_14.json written; log: " + (OUT / f"full_{side}" / "ledger.log").read_text()[:300])
            continue
        L = json.loads(f.read_text())
        ent = {s: e for s, e in L["players"].items() if e.get("lean") is not None}
        hit = {s: e for s, e in ent.items() if s in moved}
        print(f"ledger ({side}): {len(L['players'])} entries, {len(ent)} with a lean weight; leaned-by-return players on the owner's board: "
              + (", ".join(f"{names.get(s, s)} lean {e['lean']}, median_raw {e.get('median_raw')}, healthy_pts {e.get('healthy_pts')}" for s, e in hit.items()) or "none"))
        wide = OUT / f"full_{side}" / "ledger_wide.json"
        if wide.exists():
            W = json.loads(wide.read_text())
            rws = W.get("rows") or W.get("players") or {}
            it = rws.items() if isinstance(rws, dict) else ((str(r.get("id")), r) for r in rws)
            hw = [(s, r) for s, r in it if s in moved]
            print(f"  wide ledger rows: {len(rws)}; rows of return-leaned WRs: {len(hw)}; sample: "
                  + "; ".join(f"{names.get(s, s)} {json.dumps({k: r.get(k) for k in ('healthy_pts', 'lean', 'median_raw', 'recipe') if k in r})}" for s, r in hw[:4]))
    print()

    # 5. the 12 boards
    tot = Counter()
    bad = []
    changed_players = set()
    print("| Team | Player rows compared | Players whose healthy_pts changed | ... all WR with a raised return lean | Other WR / other positions changed |\n|---|---|---|---|---|")
    for f in sorted((OUT / "full_off" / "boards").glob("*.json"), key=lambda p: int(p.stem)):
        g = OUT / "full_on" / "boards" / f.name
        if not g.exists():
            print(f"| {f.stem} | no switch-on board | | | |")
            continue
        A, B = players_of(json.loads(f.read_text())), players_of(json.loads(g.read_text()))
        ch, ok, oth = set(), set(), []
        for s in A:
            if s not in B:
                continue
            pa, pb = A[s][0][1], B[s][0][1]
            if any(pa.get(k) != pb.get(k) for k in ("healthy_pts",)):
                ch.add(s)
                if pa.get("pos") == "WR" and s in moved:
                    ok.add(s)
                else:
                    oth.append(f"{pa.get('name')} ({pa.get('pos')}) {pa.get('healthy_pts')} -> {pb.get('healthy_pts')}")
        changed_players |= ch
        bad += oth
        tot["rows"] += len(set(A) & set(B))
        print(f"| {f.stem} | {len(set(A) & set(B))} | {len(ch)} | {len(ok)} | {'; '.join(oth[:6]) or 'none'} |")
    print(f"\nPlayers changed on any board: {len(changed_players)}; not explained by a raised return lean: {len(bad)}.")
    print("Changed: " + ", ".join(sorted(names.get(s, s) for s in changed_players)))


if __name__ == "__main__":
    main()
