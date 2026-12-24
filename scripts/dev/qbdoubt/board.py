"""QB asterisks on a saved full board (the ledger's week file) under each registered option for the QB in-doubt cut.
Standard library; nothing is re-scored and no switch is turned on (derived_r6.ON is patched in-process only, for the
cross-check of the wired cut). Level (active, top 12) is read from the frame, as scripts/dev/qbkcalib/board.py does.

    python3 scripts/dev/qbdoubt/inputs.py          # first: rebuilds and checks the inputs
    python3 scripts/dev/qbdoubt/board.py [<ledger week json> [<out folder>]] [--frame FILE]

Defaults: the ledger week file .cache/research/qbdoubt/ledger_2026_week_16.json (private, never committed); the frame
as run.py reads it (--frame, else <out folder>/frame.json when it exists, else reports/qb_in_doubt_cut/frame.json.gz,
else .cache/research/qbdoubt/frame.json); board_flags.json is written to <out folder>, default
reports/qb_in_doubt_cut/ (committed; `git diff` shows any change).
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

sys.path.insert(0, str(Path(__file__).resolve().parent))

import derived_r6  # noqa: E402
import inputs as IN  # noqa: E402
import play_calib as PC  # noqa: E402
import status as AV  # noqa: E402

SCORES = ROOT / "reports" / "registry" / "qb_in_doubt_cut.json"
OPTIONS = ("keep_095", "qb_derived", "mapped_calib", "served_045")
MAPPED_Q = 0.95          # the mapped_calib rule: recalibrated chance under 0.95


def flags(st, p, hurt, cut=None, q=None):
    """(in doubt, slight doubt) with the unlisted cut at `cut` on the served chance, or at 0.95 on the recalibrated
    chance q (mapped_calib). Listed, hurt and ruled-out players read status.in_doubt as it is: no cut reaches them."""
    base = AV.in_doubt(st, p, hurt)
    if AV.category(st) != AV.HEALTHY or hurt or p is None or p <= 0 or AV.is_out_now(st):
        return base, AV.slight_doubt(st, p, hurt, False)
    c = q if q is not None else p
    d = c < (MAPPED_Q if q is not None else cut)
    return d, d and 1 - c < AV.SLIGHT_MISS


def main():
    args = sys.argv[1:]
    pos = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--frame")]
    led = json.loads((Path(pos[0]) if pos else IN.LEDGER).read_text())
    outp = Path(pos[1]) if len(pos) > 1 else IN.DUR
    A = IN.read_json(IN.frame_path(args[args.index("--frame") + 1] if "--frame" in args
                                   else (outp / "frame.json") if (outp / "frame.json").exists() else None))
    sc = json.loads(SCORES.read_text())
    derived = sc["readings"]["proposed_2021_25_pick"]
    cuts = {"keep_095": AV.IN_DOUBT_P, "qb_derived": derived, "served_045": sc["variants"]["served_045"]["cut"]}
    s, w = led["season"], led["week"]
    act = {r["id"] for r in A if r["s"] == s and r["w"] in (w - 1, w - 2) and r["y"]}
    last = max(r["w"] for r in A if r["s"] == s)
    rec = {r["id"]: r["v"] for r in A if r["s"] == s and r["w"] == last and r["pos"] == "QB" and r["v"] is not None}
    top = set(sorted((i for i in rec if i in act), key=lambda i: (-rec[i], i))[:12])
    coef = json.loads(PC.QBK_PARAMS_PATH.read_text())["not_served"]["QB"]
    wired = "QB_IN_DOUBT_P" in derived_r6.VALUES and "pos" in AV.in_doubt.__code__.co_varnames
    assert not derived_r6.named_on("QB_IN_DOUBT_P"), "the switch must be off in the file"
    rows = []
    league = dict(led["league"])
    for pid, p in (led.get("players") or {}).items():          # the owner's roster sits in `players`, not `league`
        league.setdefault(pid, {**p, "roster": p.get("roster") or led.get("owner_roster_id")})
    for pid, p in league.items():
        pp = p.get("p_play")
        if p.get("pos") != "QB" or pp is None:
            continue
        m = p.get("matrix") or {}
        st, hurt = m.get("status"), m.get("p_basis") == "hurt"
        listed = AV.category(st) != AV.HEALTHY
        q = pp if hurt or st == PC.OFF_REPORT else PC.chance_qbk(float(pp), pid in act, pid in top, listed, coef)
        r = {"id": pid, "name": p.get("name"), "team": p.get("team"), "roster": p.get("roster"), "status": st,
             "p_basis": m.get("p_basis"), "p": pp, "q": round(q, 3), "frozen": bool(p.get("frozen")), "listed": listed,
             "can_differ": not listed and not hurt and 0 < pp < 1 and not AV.is_out_now(st),
             "active": pid in act, "top12": pid in top, "in_doubt": {}, "slight": {}}
        for o in OPTIONS:
            r["in_doubt"][o], r["slight"][o] = flags(st, pp, hurt, cuts.get(o), q if o == "mapped_calib" else None)
        rows.append(r)
    # today's rule, read from status itself (switch off), must be the keep_095 column
    for r in rows:
        assert r["in_doubt"]["keep_095"] == AV.in_doubt(r["status"], r["p"], r["p_basis"] == "hurt", pos="QB" if wired else None) if wired \
            else r["in_doubt"]["keep_095"] == AV.in_doubt(r["status"], r["p"], r["p_basis"] == "hurt")
    cross = None
    if wired:                                                   # the wired cut, switch patched on in-process only
        keep = derived_r6.ON
        derived_r6.ON = frozenset(set(keep) | {"QB_IN_DOUBT_P"})
        try:
            assert AV.in_doubt_p("QB") == derived, (AV.in_doubt_p("QB"), derived)
            bad = [r["name"] for r in rows
                   if AV.in_doubt(r["status"], r["p"], r["p_basis"] == "hurt", pos="QB") != r["in_doubt"]["qb_derived"]
                   or AV.slight_doubt(r["status"], r["p"], r["p_basis"] == "hurt", False, pos="QB") != r["slight"]["qb_derived"]]
        finally:
            derived_r6.ON = keep
        assert not derived_r6.named_on("QB_IN_DOUBT_P")
        cross = {"rows": len(rows), "disagree": bad, "cut_read": derived}
        assert not bad, bad
    rows.sort(key=lambda r: (str(r["roster"]).zfill(3), -r["p"]))

    def count(rs, kind="in_doubt"):
        return {o: sum(r[kind][o] for r in rs) for o in OPTIONS}

    def names(rs, o, kind="in_doubt"):
        return [f"{r['name']} ({r['team']}, {r['status'] or 'no listing'}, {round(100 * r['p'])}%)" for r in rs if r[kind][o]]

    groups = [str(i) for i in range(1, 13)] + ["fa"]
    per = {}
    for g in groups:
        rs = [r for r in rows if str(r["roster"]) == g]
        per[g] = {"qbs": len(rs), "unlisted_can_differ": sum(r["can_differ"] for r in rs),
                  "kicked_off": sum(r["frozen"] for r in rs), "asterisks": count(rs), "slight": count(rs, "slight"),
                  "names": {o: names(rs, o) for o in OPTIONS},
                  "all": [{k: r[k] for k in ("name", "team", "status", "p", "q", "frozen", "top12", "active")} for r in rs]}
    other = [r for r in rows if str(r["roster"]) not in groups]
    settled = Counter(r["p"] for r in rows if r["can_differ"] and r["top12"])
    settled_p = settled.most_common(1)[0][0] if settled else None
    all_unl = Counter(r["p"] for r in rows if r["can_differ"])
    margin = {o: round(settled_p - c, 3) for o, c in cuts.items()} if settled_p is not None else None
    # mapped_calib flags on q < 0.95: the margin on the served scale is to the implied cut for a starter-level QB
    imp = sc["variants"]["mapped_calib"]["implied_served_cuts"]
    if margin is not None:
        margin["mapped_calib"] = round(settled_p - imp["starter_level"], 3)
    out = {"season": s, "week": w, "built_utc": led.get("last_build"), "ledger_file": f"origin/ledger:{s}/week_{w:02d}.json",
           "options": {**cuts, "mapped_calib": f"q < {MAPPED_Q} (served-scale implied: starter-level {imp['starter_level']}, active not top 12 {imp['active_not_top_12']})"},
           "wired": wired, "switch_on_in_file": derived_r6.named_on("QB_IN_DOUBT_P"), "cross_check_wired_cut": cross,
           "qbs_with_a_chance": len(rows), "qbs_outside_rosters_and_fa": len(other),
           "unlisted_can_differ": sum(r["can_differ"] for r in rows), "kicked_off": sum(r["frozen"] for r in rows),
           "totals": {"asterisks": count(rows), "slight": count(rows, "slight"),
                      "asterisks_on_the_12_boards": count([r for r in rows if str(r["roster"]) in groups[:12]]),
                      "asterisks_unlisted": count([r for r in rows if r["can_differ"]]),
                      "names": {o: names(rows, o) for o in OPTIONS}},
           "changes_vs_keep_095": {o: [r["name"] for r in rows if r["in_doubt"][o] != r["in_doubt"]["keep_095"]] for o in OPTIONS},
           "hair_trigger": {"settled_expected_starter_chance": settled_p,
                            "starter_level_unlisted_chances": {str(k): v for k, v in sorted(settled.items())},
                            "all_unlisted_chances": {str(k): v for k, v in sorted(all_unl.items())},
                            "margin_to_cut": margin},
           "per_roster": per, "rows": rows}
    (outp / "board_flags.json").write_text(json.dumps(out, indent=1))
    print("week", w, "built", out["built_utc"], "QBs", len(rows), "unlisted", out["unlisted_can_differ"], "kicked off", out["kicked_off"],
          "wired", wired, "cross", cross)
    print("roster  qbs unl " + " ".join(OPTIONS))
    for g in groups:
        print(g.rjust(6), per[g]["qbs"], per[g]["unlisted_can_differ"], [per[g]["asterisks"][o] for o in OPTIONS], per[g]["names"]["keep_095"])
    print("totals", out["totals"]["asterisks"], "slight", out["totals"]["slight"], "unlisted", out["totals"]["asterisks_unlisted"])
    print("changes", out["changes_vs_keep_095"])
    print("hair trigger", out["hair_trigger"])
    for r in rows:
        print(r["roster"], r["name"], r["team"], r["status"], r["p_basis"], r["p"], r["q"], "frozen" if r["frozen"] else "", "top12" if r["top12"] else "",
              r["in_doubt"], r["slight"])


if __name__ == "__main__":
    main()
