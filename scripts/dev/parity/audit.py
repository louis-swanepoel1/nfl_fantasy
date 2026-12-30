#!/usr/bin/env python3
"""Board parity audit (research; reports/board_parity.md section 1). Standard library only.

Compares the owner's published board with every other team's published board:
    python3 -I scripts/dev/parity/audit.py <data dir> [--out <dir>] [--depth N]
<data dir> holds board.json, teams.json and boards/{roster_id}.json, as on the site (data/).
Writes audit.json and audit.md to --out (default: <data dir>/../audit) and prints the Markdown.
Exits 0 when the comparison ran (differences are the result, not a failure); 2 on unreadable input.

--strict (board parity round 2, test 17; owner, 29 Dec 2026: "Same look, same schedule") also exits 1 when any
path differs by ownership: present, filled or typed one way on the owner's board and the other way on every
other board (a key one board has and another lacks follows that roster, not who owns it), unless it is a
roster-state key (ROSTER_STATE) or named with --allow. It also fails on a teams.json row "skipped:" or
"queued:" (the schedule, never a failure), a missing board, wrap.prev.by_roster on the owner's board, a warning
on every other board but not his, or one only he has that is not the season guard's (OWNER_ONLY_WARNING: the
parity set's owner-only lines). A failed team ("failed:", "timed out:") keeps its last good board: listed,
not a fault.

What it separates:
- SHAPE differences: a key, field, section or card kind present on one side and absent (or of another
  type) on the other. These are what "same look" is about.
- DATA differences that follow from the roster (other names, numbers, list lengths): counted, not listed.
The downloaded JSON is data only: nothing in it is executed or imported.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

SAST = timezone(timedelta(hours=2))
KIND_KEYS = ("kind", "type", "action", "state")   # short fields that name a card kind (labels and verdicts hold names)
# Optional keys that follow a roster's state (reports/board_parity.md 7.2: a late swap, a QB change touching his
# team, a held or demoted waiver row, an absence's priced weeks, a week suggestion): one team can be the only one.
ROSTER_STATE = ("late_swap", "qb_changes", "waivers.held", "waivers.returns_demoted", "players[].ros",
                "suggestions.week")
# The parity set's owner-only lines (point 1): the season guard's page lines (scripts/season_guard.py page_line).
OWNER_ONLY_WARNING = re.compile(r"see the Wrap\.$|off on the owner's word")


def load(path: Path):
    return json.loads(path.read_text())


def sast(iso: str | None) -> str | None:
    if not iso:
        return None
    try:
        d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return None
    return d.astimezone(SAST).strftime("%a %d %b %H:%M SAST")


def hours_between(a: str | None, b: str | None) -> float | None:
    try:
        x = datetime.fromisoformat(a.replace("Z", "+00:00"))
        y = datetime.fromisoformat(b.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return None
    return round((y - x).total_seconds() / 3600, 2)


def tname(v) -> str:
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "bool"
    if isinstance(v, (int, float)):
        return "num"
    if isinstance(v, str):
        return "str"
    if isinstance(v, list):
        return "list"
    return "dict"


def looks_keyed(d: dict) -> bool:
    """A dict keyed by ids, weeks or names (not a record): compare its values as one merged item."""
    ks = list(d)
    if len(ks) < 4:
        return bool(ks) and all(k.isdigit() for k in ks)
    digit = sum(1 for k in ks if k.isdigit() or k[:1].isdigit())
    return digit >= 0.8 * len(ks)


def shape(v, depth: int, path: str = "", out: dict | None = None) -> dict:
    """{path: Counter(types)}; list items and id-keyed dict values merge under path[] / path{}."""
    out = {} if out is None else out
    out.setdefault(path or "$", Counter())[tname(v)] += 1
    if depth <= 0:
        return out
    if isinstance(v, dict):
        if looks_keyed(v):
            for x in v.values():
                shape(x, depth - 1, f"{path}{{}}", out)
        else:
            for k, x in v.items():
                shape(x, depth - 1, f"{path}.{k}" if path else k, out)
    elif isinstance(v, list):
        for x in v:
            shape(x, depth - 1, f"{path}[]", out)
    return out


def sizes(v, depth: int, path: str = "", out: dict | None = None) -> dict:
    """{path: length} for lists and id-keyed dicts (first occurrence per path; top levels only)."""
    out = {} if out is None else out
    if depth <= 0:
        return out
    if isinstance(v, dict):
        if looks_keyed(v):
            out.setdefault(path + "{}", len(v))
        else:
            for k, x in v.items():
                sizes(x, depth - 1, f"{path}.{k}" if path else k, out)
    elif isinstance(v, list):
        out.setdefault(path + "[]", len(v))
    return out


def kinds(v, path: str = "", out: dict | None = None, depth: int = 6) -> dict:
    """{path.key: set(values)} for the short string fields that name a card kind."""
    out = defaultdict(set) if out is None else out
    if depth <= 0:
        return out
    if isinstance(v, dict):
        keyed = looks_keyed(v)
        for k, x in v.items():
            p = f"{path}{{}}" if keyed else (f"{path}.{k}" if path else k)
            if not keyed and k in KIND_KEYS and isinstance(x, str) and len(x) <= 40:
                out[p].add(x)
            kinds(x, p, out, depth - 1)
    elif isinstance(v, list):
        for x in v:
            kinds(x, f"{path}[]", out, depth - 1)
    return out


def strings(v, out: list | None = None) -> list:
    out = [] if out is None else out
    if isinstance(v, str):
        out.append(v)
    elif isinstance(v, dict):
        for x in v.values():
            strings(x, out)
    elif isinstance(v, list):
        for x in v:
            strings(x, out)
    return out


def named_paths(v, name: str, path: str = "", out: set | None = None) -> set:
    out = set() if out is None else out
    if isinstance(v, str):
        if name and name in v:
            out.add(path)
    elif isinstance(v, dict):
        keyed = looks_keyed(v)
        for k, x in v.items():
            named_paths(x, name, f"{path}{{}}" if keyed else (f"{path}.{k}" if path else k), out)
    elif isinstance(v, list):
        for x in v:
            named_paths(x, name, f"{path}[]", out)
    return out


def emptyish(types: Counter | None) -> bool:
    return not types or set(types) <= {"null"}


def compare(owner: dict, other: dict, depth: int) -> dict:
    so, st = shape(owner, depth), shape(other, depth)
    miss, extra, typ, null_other, null_owner = [], [], [], [], []
    for p in sorted(set(so) | set(st)):
        a, b = so.get(p), st.get(p)
        parent = p.rsplit(".", 1)[0] if "." in p else None
        if a and not b:
            # report only the highest missing path
            if not any(p.startswith(m + ".") or p.startswith(m + "[") or p.startswith(m + "{") for m in miss + null_other):
                miss.append(p)
        elif b and not a:
            if not any(p.startswith(m + ".") or p.startswith(m + "[") or p.startswith(m + "{") for m in extra + null_owner):
                extra.append(p)
        else:
            ta, tb = set(a), set(b)
            if emptyish(b) and not emptyish(a):
                null_other.append(p)
            elif emptyish(a) and not emptyish(b):
                null_owner.append(p)
            elif (ta - {"null"}) != (tb - {"null"}) and (ta - {"null"}) and (tb - {"null"}):
                typ.append(f"{p}: owner {'/'.join(sorted(ta))} vs {'/'.join(sorted(tb))}")
        del parent
    return {"missing_on_other": miss, "extra_on_other": extra, "null_on_other": null_other,
            "null_on_owner": null_owner, "type_differs": typ}


def under(path: str, prefixes) -> bool:
    return any(path == x or path.startswith(x + ".") or path.startswith(x + "[") or path.startswith(x + "{") for x in prefixes)


def strict_faults(res: dict, owner: dict, rows: dict, n: int, allow=()) -> list:
    """Every way the set differs by ownership (see --strict in the module notes); [] means it passes."""
    faults = []
    keep = tuple(ROSTER_STATE) + tuple(allow)
    if n:
        for kind, items in res["shape"].items():
            for r in items:
                if r["boards"] == n and not under(r["path"].split(":")[0], keep):
                    faults.append(f"ownership path ({kind}, all {n} other boards): {r['path']}")
    for rid, r in sorted(rows.items()):
        if rid == res["owner_roster_id"]:
            continue
        reason = str(r.get("reason") or "")
        if reason.startswith(("skipped", "queued")):
            faults.append(f"teams.json roster {rid}: {reason} (the schedule, not a failure)")
        if r.get("board") is False:
            faults.append(f"teams.json roster {rid}: no board")
    for u in res["unreadable"]:
        faults.append(f"board unreadable: {u}")
    if res["owner_wrap_prev_by_roster"]["teams"]:
        faults.append(f"owner's board carries wrap.prev.by_roster ({res['owner_wrap_prev_by_roster']['teams']} teams)")
    w = res["warnings"]
    for line in w["owner_only"]:
        if not OWNER_ONLY_WARNING.search(line):
            faults.append(f"warning on the owner's board only: {line}")
    for line, c in w["others_only"].items():
        if c == n:
            faults.append(f"warning on every other board, not the owner's: {line}")
    return faults


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("data", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--depth", type=int, default=4, help="key-tree depth (default 4: sections, their lists, row fields)")
    ap.add_argument("--strict", action="store_true", help="exit 1 when any path differs by ownership (module notes)")
    ap.add_argument("--allow", default="", help="more paths to leave out of --strict, comma-separated (say why in the report)")
    a = ap.parse_args(argv)
    try:
        owner = load(a.data / "board.json")
        idx = load(a.data / "teams.json")
    except (OSError, ValueError) as e:
        print(f"cannot read the owner's board or teams.json: {e}", file=sys.stderr)
        return 2
    owner_id = idx.get("owner_roster_id")
    rows = {t["roster_id"]: t for t in idx.get("teams") or []}
    boards, unread = {}, []
    for rid in sorted(rows):
        p = a.data / "boards" / f"{rid}.json"
        try:
            boards[rid] = load(p)
        except (OSError, ValueError) as e:
            unread.append(f"{rid}: {type(e).__name__}")
    others = {rid: b for rid, b in boards.items() if rid != owner_id}
    n = len(others)
    owner_team = (owner.get("team") or {}).get("name") or ""

    # --- freshness
    fresh = [{"file": "board.json", "roster_id": owner_id, "generated_at": owner.get("generated_at"),
              "sast": sast(owner.get("generated_at")), "hours_behind_owner": 0.0, "bytes": (a.data / "board.json").stat().st_size}]
    for rid, b in sorted(boards.items()):
        r = rows.get(rid, {})
        fresh.append({"file": f"boards/{rid}.json", "roster_id": rid, "generated_at": b.get("generated_at"),
                      "sast": sast(b.get("generated_at")),
                      "hours_behind_owner": hours_between(b.get("generated_at"), owner.get("generated_at")),
                      "bytes": (a.data / "boards" / f"{rid}.json").stat().st_size,
                      "teams_json": {k: r.get(k) for k in ("board", "stale", "built_at", "reason")}})
    behind = [f["hours_behind_owner"] for f in fresh if f["roster_id"] != owner_id and f["hours_behind_owner"] is not None]
    reasons = Counter((rows[r].get("reason") or "none") for r in others)

    # --- shape
    per = {rid: compare(owner, b, a.depth) for rid, b in others.items()}
    agg = {k: Counter() for k in ("missing_on_other", "extra_on_other", "null_on_other", "null_on_owner", "type_differs")}
    ex = defaultdict(dict)
    for rid, d in per.items():
        for k, xs in d.items():
            for x in xs:
                agg[k][x] += 1
                ex[k].setdefault(x, rid)
    # the owner's own copy in boards/: differences there are not about who the team is
    self_cmp = compare(owner, boards[owner_id], a.depth) if owner_id in boards else None
    self_equal = owner_id in boards and boards[owner_id] == owner

    # --- top-level sections
    sections = []
    for k in sorted(set(owner) | {k for b in others.values() for k in b}):
        have = sum(1 for b in others.values() if k in b and b[k] not in (None, [], {}))
        sections.append({"section": k, "owner": tname(owner.get(k)) if k in owner else "absent",
                         "owner_filled": owner.get(k) not in (None, [], {}),
                         "others_filled": have, "of": n})

    # --- list lengths (depth 3)
    so = sizes(owner, 3)
    lens = []
    for p in sorted(so):
        vals = [sizes(b, 3).get(p) for b in others.values()]
        nums = [v for v in vals if v is not None]
        lens.append({"path": p, "owner": so[p], "others_min": min(nums) if nums else None,
                     "others_max": max(nums) if nums else None,
                     "others_median": sorted(nums)[len(nums) // 2] if nums else None,
                     "absent_on": vals.count(None)})
    lens_diff = [x for x in lens if x["others_max"] is not None and (x["owner"] > x["others_max"] or x["owner"] < x["others_min"])]

    # --- card kinds
    ko = kinds(owner)
    kall = defaultdict(lambda: defaultdict(int))
    for b in others.values():
        for p, vs in kinds(b).items():
            for v in vs:
                kall[p][v] += 1
    kind_diff = []
    for p in sorted(set(ko) | set(kall)):
        only_owner = sorted(ko.get(p, set()) - set(kall.get(p, {})))
        only_other = {v: c for v, c in sorted(kall.get(p, {}).items()) if v not in ko.get(p, set())}
        if only_owner or only_other:
            kind_diff.append({"path": p, "only_owner": only_owner, "only_others": only_other})

    # --- warnings and text
    ow = set(owner.get("warnings") or [])
    wc = Counter()
    for b in others.values():
        for w in set(b.get("warnings") or []):
            wc[w] += 1
    warn = {"owner_only": sorted(ow - set(wc)), "others_only": {w: c for w, c in wc.items() if w not in ow},
            "shared": {w: wc[w] for w in sorted(ow & set(wc))},
            "owner_count": len(owner.get("warnings") or []),
            "others_counts": sorted(len(b.get("warnings") or []) for b in others.values())}
    name_paths = Counter()      # where another board's text holds the owner's team name (as a league member)
    for b in others.values():
        for p in named_paths(b, owner_team):
            name_paths[p] += 1
    names_owner_any = sum(1 for b in others.values() if owner_team and any(owner_team in s for s in strings(b)))
    by_roster = ((owner.get("wrap") or {}).get("prev") or {}).get("by_roster")
    word_owner = Counter()
    for rid, b in others.items():
        for s in strings(b):
            if "owner" in s.lower() and len(s) < 300:
                word_owner[s] += 1
    goals_same = sum(1 for b in others.values() if b.get("goals") == owner.get("goals"))
    src_same = sum(1 for b in others.values() if b.get("sources") == owner.get("sources"))
    model_same = sum(1 for b in others.values() if b.get("model") == owner.get("model"))
    acc_same = sum(1 for b in others.values() if b.get("accuracy") == owner.get("accuracy"))
    week_same = sum(1 for b in others.values() if b.get("week") == owner.get("week"))

    res = {"data_dir": str(a.data), "owner_roster_id": owner_id, "others": n, "unreadable": unread,
           "teams_json_generated_at": idx.get("generated_at"), "teams_json_sast": sast(idx.get("generated_at")),
           "freshness": fresh, "hours_behind_owner": {"min": min(behind) if behind else None, "max": max(behind) if behind else None},
           "stale_in_teams_json": sum(1 for r in others if rows[r].get("stale")), "reasons": dict(reasons),
           "owner_copy_equal_to_board_json": self_equal, "owner_copy_shape_diff": self_cmp,
           "shape": {k: [{"path": p, "boards": c, "example_roster": ex[k][p]} for p, c in sorted(v.items(), key=lambda t: (-t[1], t[0]))]
                     for k, v in agg.items()},
           "sections": sections, "list_lengths_outside_others_range": lens_diff, "list_lengths": lens,
           "card_kinds": kind_diff, "warnings": warn,
           "owner_team_named_on_other_boards": {"anywhere": names_owner_any, "of": n,
                                               "paths": [{"path": p, "boards": c} for p, c in sorted(name_paths.items())]},
           "owner_wrap_prev_by_roster": {"teams": len(by_roster) if isinstance(by_roster, dict) else 0,
                                         "bytes": len(json.dumps(by_roster, separators=(",", ":"))) if by_roster else 0},
           "strings_with_word_owner": [{"text": s, "boards": c} for s, c in word_owner.most_common(30)],
           "same_as_owner": {"goals": goals_same, "sources": src_same, "model": model_same, "accuracy": acc_same,
                             "week": week_same, "of": n}}

    md = [f"# Board parity audit ({n} other boards vs roster {owner_id}; key tree to depth {a.depth})", "",
          "## Freshness", "", "| file | built (SAST) | hours behind the owner's | bytes | teams.json stale | reason |", "|---|---|---|---|---|---|"]
    for f in fresh:
        tj = f.get("teams_json") or {}
        md.append(f"| {f['file']} | {f['sast']} | {f['hours_behind_owner']} | {f['bytes']} | {tj.get('stale', '')} | {tj.get('reason') or ''} |")
    md += ["", f"teams.json built {res['teams_json_sast']}; {res['stale_in_teams_json']} of {n} marked stale; reasons {dict(reasons)}.",
           f"Owner's copy boards/{owner_id}.json equals board.json: {self_equal}.", "",
           "## Shape differences (a path on one side and not the other)", "",
           "| difference | path | boards of %d | example roster |" % n, "|---|---|---|---|"]
    label = {"missing_on_other": "on the owner's, absent on the other", "extra_on_other": "on the other, absent on the owner's",
             "null_on_other": "filled on the owner's, null on the other", "null_on_owner": "null on the owner's, filled on the other",
             "type_differs": "type differs"}
    for k in label:
        for r in res["shape"][k]:
            md.append(f"| {label[k]} | `{r['path']}` | {r['boards']} | {r['example_roster']} |")
    if self_cmp is not None:
        md += ["", f"Same comparison, owner's board.json vs its own copy boards/{owner_id}.json: "
               + "; ".join(f"{label[k]}: {len(v)}" for k, v in self_cmp.items()) + "."]
    md += ["", "## Top-level sections", "", "| section | owner | others filled (of %d) |" % n, "|---|---|---|"]
    for s in sections:
        md.append(f"| `{s['section']}` | {s['owner']}{'' if s['owner_filled'] else ' (empty)'} | {s['others_filled']} |")
    md += ["", "## List lengths where the owner's is outside every other board's range (depth 3)", "",
           "| path | owner | others min | median | max | absent on |", "|---|---|---|---|---|---|"]
    for x in lens_diff:
        md.append(f"| `{x['path']}` | {x['owner']} | {x['others_min']} | {x['others_median']} | {x['others_max']} | {x['absent_on']} |")
    md += ["", "## Card kinds on one side only", "", "| path | only on the owner's | only on others (boards) |", "|---|---|---|"]
    for x in kind_diff:
        md.append(f"| `{x['path']}` | {', '.join(x['only_owner'])} | {', '.join(f'{v} ({c})' for v, c in x['only_others'].items())} |")
    md += ["", "## Warnings and text", "",
           f"- Owner's board: {warn['owner_count']} warnings; others: {warn['others_counts']}.",
           f"- Only on the owner's: {warn['owner_only']}",
           f"- Only on others: {warn['others_only']}",
           f"- Shared (boards of {n}): {warn['shared']}",
           f"- Owner's team name on another board: {names_owner_any} of {n}, at: "
           + "; ".join(f"`{p}` ({c})" for p, c in sorted(name_paths.items())) + ".",
           f"- Owner's board carries every team's wrap part (`wrap.prev.by_roster`): {res['owner_wrap_prev_by_roster']}.",
           f"- Same as the owner's: goals {goals_same}, sources {src_same}, model {model_same}, accuracy {acc_same}, week {week_same} (of {n}).",
           "- Strings holding the word 'owner': " + ("; ".join(f"\"{x['text'][:120]}\" ({x['boards']})" for x in res["strings_with_word_owner"][:8]) or "none")]
    faults = strict_faults(res, owner, rows, n, [x for x in a.allow.split(",") if x]) if a.strict else None
    if faults is not None:
        res["strict"] = {"pass": not faults, "faults": faults, "roster_state": list(ROSTER_STATE),
                         "allowed": [x for x in a.allow.split(",") if x]}
        md += ["", "## Strict parity", "", f"strict: {'PASS' if not faults else 'FAIL'} ({len(faults)} faults)"]
        md += [f"- {f}" for f in faults]
    out = a.out or (a.data.parent / "audit")
    out.mkdir(parents=True, exist_ok=True)
    (out / "audit.json").write_text(json.dumps(res, indent=1, default=str))
    (out / "audit.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(main())
