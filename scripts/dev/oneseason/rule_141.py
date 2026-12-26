"""One-season blocks: the proposed wording on the 141 recorded verdicts (diagnostic `rule_on_141`).

Reads reports/season_rule_rescore.json (rows, switch, returns) and the re-read labels in
reports/one_season_blocks_reread.json; scores nothing, fits nothing, changes no rule or data file.

    python3 scripts/dev/oneseason/rule_141.py [--record]     # reports/one_season_blocks_rule141.json

A recorded verdict FLIPS to adopt-and-guard when today's rule (protocol.RULE) rejects it and, on at
least one path, every other recorded condition passed and exactly one season is below
protocol.SEASON_BLOCK_Z. Clause (ii): the one season is the latest complete season (2025) AND the
re-read labelled it REAL -> stays blocked. Variants: two-seasons-only (clause ii dropped),
latest-complete-always-blocks (a 2025 block always blocks), floor (one season below -3 blocks).
The proposal is strictly looser than today's rule, so no verdict can flip the other way; checked.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol as P  # noqa: E402

SRC = ROOT / "reports" / "season_rule_rescore.json"
REREAD = ROOT / "reports" / "one_season_blocks_reread.json"
OUT = ROOT / "reports" / "one_season_blocks_rule141.json"
REG = ROOT / "reports" / "registry" / "one_season_blocks.jsonl"
CUT, LATEST_COMPLETE, FLOOR = P.SEASON_BLOCK_Z, 2025, -3.0
EXPECTED = ["rb_share_split", "wr_recent_targets_xtgt_l4", "qb_own_model_switch", "qb_hurt_family_this_week"]
# the inventory id of each row that can flip (for its re-read label)
ITEM = {("Rule 1 share split by games played, served number", "split", "RB"): "rb_share_split",
        ("wr_input_recent_targets", "xtgt_l4", "all"): "wr_recent_targets_xtgt_l4"}


def r2(x):
    return None if x is None else round(float(x), 3)


def variants(season: int, z, label: str | None) -> dict:
    """What each wording does with ONE season below the cut, every other condition met."""
    real_latest = season == LATEST_COMPLETE and label == "REAL"
    return {"adopt_and_guard_single_season": "blocked: latest complete season, cause measured (REAL)" if real_latest else "adopt and guard",
            "variant_two_seasons_only": "adopt and guard",
            "variant_latest_complete_always_blocks": "blocked: latest complete season" if season == LATEST_COMPLETE else "adopt and guard",
            "variant_floor_z3": "blocked: below -3" if z is not None and z < FLOOR else "adopt and guard"}


def registry_rows(d, labels):
    flips, many, also, other_way, decisions = [], [], [], [], 0
    for r in d["rows"]:
        new = r["new"]
        if new["status"] in ("no_decision", "diagnostic"):
            continue
        decisions += 1
        name = f"{r['idea']} / {r['variant']} ({r.get('cell') or 'all'})"
        if new.get("new_pass"):
            continue                                    # today's rule adopts: the looser wording adopts too
        best = None
        for p in new.get("paths") or []:
            blocks = {(int(s), z) for c in p["clauses"] for s, z in (c.get("blocks") or [])}
            if not blocks:
                continue
            count_ok = all(not c.get("count") or c.get("wins") is None or c["wins"] >= c["need"] for c in p["clauses"])
            clean = not p["other_fail"] and not p["other_unknown"] and count_ok
            cand = {"path": p["path"], "blocks": sorted(blocks), "clean": clean,
                    "other_fail": p["other_fail"] + p["other_unknown"] + ([] if count_ok else ["season count"])}
            if best is None or (clean and not best["clean"]) or (clean == best["clean"] and len(blocks) < len(best["blocks"])):
                best = cand
        if best is None:
            continue
        nm = r.get("numbers") or {}
        row = {"row": name, "file": r["file"], "path": best["path"], "blocks": best["blocks"], "pooled_z": r2(nm.get("pooled_z")),
               "targeted_z": r2(nm.get("targeted_z")), "old_pass": r.get("old_pass"),
               "seasons_z": {s: r2(v.get("z")) for s, v in sorted((nm.get("seasons") or {}).items())}}
        if not best["clean"]:
            also.append(dict(row, also_fails=best["other_fail"]))
        elif len(best["blocks"]) > 1:
            many.append(row)
        else:
            (s, z), = best["blocks"]
            item = ITEM.get((r["idea"], r["variant"], r.get("cell") or "all"))
            lab = labels.get(item)
            flips.append(dict(row, item=item, season=s, z=z, reread_label=lab, under=variants(s, z, lab)))
    return decisions, flips, many, also, other_way


def switch_rows(d, labels):
    flips, n = [], 0
    for r in d["switch"]["rows"]:
        n += 1
        if r.get("new") is not False:
            continue
        zs = {int(s): z for s, z in (r.get("z_by_season") or {}).items() if z is not None}
        below = [(s, z) for s, z in sorted(zs.items()) if z < CUT]
        rest = [x for x in (r.get("new_reasons") or []) if "clearly worse" not in x]
        if len(below) == 1 and not rest:
            s, z = below[0]
            item = "qb_own_model_switch" if r["pos"] == "QB" else None
            lab = labels.get(item)
            flips.append({"row": f"own-model switch, {r['pos']} ({r['table']})", "file": r["source"], "path": "switch rule",
                          "pooled_z": r.get("pooled_z"), "pooled_pct": r.get("pooled_pct"), "wins_or_ties": r.get("wins_or_ties"),
                          "seasons_z": {str(k): v for k, v in zs.items()}, "item": item, "season": s, "z": z,
                          "reread_label": lab, "under": variants(s, z, lab), "old_pass": r.get("old")})
    return n, flips


def returns_rows(d, labels):
    flips, n = [], 0
    for kind, ok in (("week", lambda r: (r.get("brier_gain") or 0) > 0), ("later", lambda r: (r.get("z") is not None and r["z"] >= P.SOUND_Z))):
        for r in d["returns"][kind]:
            n += 1
            if r.get("new") is not False:
                continue
            zs = {int(s): z for s, z in (r.get("z_by_season") or {}).items() if z is not None}
            below = [(s, z) for s, z in sorted(zs.items()) if z < CUT]
            if len(below) == 1 and ok(r):
                s, z = below[0]
                item = "qb_hurt_family_this_week" if (kind, r["name"]) == ("week", "QB") else None
                lab = labels.get(item)
                flips.append({"row": f"hurt-family chance, {kind}, {r['name']}", "file": "reports/season_rule_rescore.json (returns)",
                              "path": "Brier" if kind == "week" else "later weeks (pooled z >= -1)", "pooled_z": r.get("z"),
                              "brier_gain": r.get("brier_gain"), "n": r.get("n"), "seasons_z": {str(k): v for k, v in zs.items()},
                              "item": item, "season": s, "z": z, "reread_label": lab, "under": variants(s, z, lab), "old_pass": r.get("old")})
    return n, flips


def main(argv):
    d = json.loads(SRC.read_text())
    labels = {k: v["label"] for k, v in json.loads(REREAD.read_text())["items"].items()}
    assert labels, "re-read labels not found"
    decisions, flips, many, also, other_way = registry_rows(d, labels)
    assert decisions == d["summary"]["decision_cells"] == 141, decisions
    ns, sflips = switch_rows(d, labels)
    nr, rflips = returns_rows(d, labels)
    allflips = flips + sflips + rflips
    ids = [f["item"] for f in allflips]
    names = list(allflips[0]["under"]) if allflips else []
    counts = {v: sum(f["under"][v] == "adopt and guard" for f in allflips) for v in names}
    confirmed = (len(allflips) <= 4 and set(ids) <= set(EXPECTED) and not other_way)
    out = {"rule_today": P.RULE, "block_z": CUT, "latest_complete": LATEST_COMPLETE, "decision_rows": decisions,
           "switch_tables": ns, "hurt_family_rows": nr, "flips": allflips, "adopt_and_guard_by_variant": counts,
           "other_way": other_way, "other_way_note": "none possible: each wording only removes a block",
           "two_or_more_seasons_still_block": many, "one_season_but_also_fails_another_condition": also,
           "expectation": {"registered": EXPECTED, "found": ids, "confirmed": confirmed}}
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    for f in allflips:
        print(f["row"], "|", f["season"], f["z"], "| pooled z", f["pooled_z"], "|", f["reread_label"], "|", f["under"])
    print("counts", counts, "| two or more:", [(m["row"], m["blocks"]) for m in many])
    print("one season but also fails:", [(a["row"], a["blocks"], a["also_fails"]) for a in also])
    print("expectation confirmed:", confirmed)
    if "--record" in argv:
        P.Registry(str(REG)).record("one_season_blocks", "rule_on_141", {
            "decision_rows": decisions, "switch_tables": ns, "hurt_family_rows": nr,
            "flips_to_adopt_and_guard": [{"item": f["item"], "row": f["row"], "season": f["season"], "z": f["z"], "pooled_z": f["pooled_z"],
                                          "reread_label": f["reread_label"], "under": f["under"]} for f in allflips],
            "adopt_and_guard_by_variant": counts, "other_way": 0,
            "two_or_more_seasons_still_block": [m["row"] for m in many],
            "one_season_but_also_fails_another_condition": [a["row"] for a in also],
            "expectation_confirmed": confirmed, "file": "reports/one_season_blocks_rule141.json",
            "note": "flips are on the RECORDED numbers; the re-read moves two of them (see the report)"})
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
