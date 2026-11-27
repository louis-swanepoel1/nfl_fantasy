"""Coming weeks: what each position needs, week by week, from byes and injuries
(standard library only). Replaces the Byes tab (owner, Nov 2026: "a future looking
segment for what is needed per position based on byes").

For every week from now to Week 17 it counts the rostered players who can play at
each lineup position (not on bye, not on IR/PUP/suspended, and not Out or Doubtful
in the current week) against the slots the lineup needs, flex included, and names
the starters who are missing. Weeks 15-17 also list every starter's playoff opponent.

    coming.coming_block(board) -> board["coming"]
"""
from __future__ import annotations

FLEX_SLOTS = {"FLEX": ("RB", "WR", "TE"), "WRRB_FLEX": ("RB", "WR"), "REC_FLEX": ("WR", "TE"),
              "SUPER_FLEX": ("QB", "RB", "WR", "TE")}
BASE = ("QB", "RB", "WR", "TE", "K", "DEF")
DEFAULT_SLOTS = ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF"]
LONG_OUT = ("IR", "PUP", "Sus", "Suspended", "NFI")       # out for every week shown
WEEK_OUT = ("Out", "Doubtful")                            # out this week only
PLAYOFF_WEEKS = (15, 16, 17)


def _unavailable(p: dict, week: int, now: int, bye: bool) -> str | None:
    if bye:
        return "bye"
    st = (p.get("injury") or {}).get("status")
    if st in LONG_OUT or p.get("slot") == "IR" or p.get("on_ir"):
        return {"Sus": "suspended", "Suspended": "suspended"}.get(st, st if st in LONG_OUT else "IR")
    if week == now and st in WEEK_OUT:
        return st.lower()
    return None


def coming_block(board: dict) -> dict | None:
    by = board.get("byes") or {}
    weeks = by.get("weeks") or []
    if not weeks:
        return None
    now = board.get("week") or weeks[0]
    players = {p["id"]: p for p in board.get("players") or [] if p.get("id")}
    slots = [l.get("slot") for l in board.get("lineup") or [] if l.get("slot")] or list(DEFAULT_SLOTS)
    need = {pos: sum(1 for s in slots if s == pos) for pos in BASE}
    flex = [FLEX_SLOTS[s] for s in slots if s in FLEX_SLOTS]
    rows = [r for r in by.get("rows") or [] if r.get("pos") in BASE]
    out_weeks = []
    for i, w in enumerate(weeks):
        avail, missing = {pos: [] for pos in BASE}, []
        for r in rows:
            cell = (r.get("cells") or [])[i] if i < len(r.get("cells") or []) else {}
            why = _unavailable(players.get(r.get("player_id"), {}), w, now, bool(cell.get("bye")))
            if why:
                if r.get("starter"):
                    missing.append({"name": r["name"], "pos": r["pos"], "why": why})
            else:
                avail[r["pos"]].append(r["name"])
        positions = []
        spare = {pos: len(avail[pos]) - need[pos] for pos in BASE}
        for pos in BASE:
            if not need[pos]:
                continue
            have = len(avail[pos])
            state = "short" if have < need[pos] else ("thin" if have == need[pos] and pos in ("RB", "WR", "TE") else "ok")
            positions.append({"pos": pos, "need": need[pos], "have": have, "state": state,
                              "out": [m["name"] for m in missing if m["pos"] == pos]})
        # Flex: what's left at the eligible positions after the base slots.
        if flex:
            left = sum(max(0, spare[p]) for p in set(x for f in flex for x in f))
            have = left
            positions.append({"pos": "FLEX", "need": len(flex), "have": have,
                              "state": "short" if have < len(flex) else ("thin" if have == len(flex) else "ok"),
                              "out": []})
        short = [x for x in positions if x["state"] == "short"]
        if short:
            text = "Need " + ", ".join(f"{x['need'] - x['have']} {'RB/WR/TE' if x['pos'] == 'FLEX' else x['pos']}"
                                       for x in short)
        elif any(x["state"] == "thin" for x in positions):
            text = "Covered, no spare at " + ", ".join(x["pos"] for x in positions if x["state"] == "thin")
        else:
            text = "Covered"
        if missing:
            text += ": " + ", ".join(f"{m['name']} ({m['why']})" for m in missing)
        out_weeks.append({"week": w, "playoff": w in PLAYOFF_WEEKS, "positions": positions,
                          "missing": missing, "short": bool(short), "text": text})
    playoffs = [{"name": r["name"], "pos": r["pos"], "starter": bool(r.get("starter")),
                 "opps": [{"week": c["week"], "opp": None if c.get("bye") else c.get("opp")}
                          for c in r.get("cells") or [] if c.get("week") in PLAYOFF_WEEKS]}
                for r in rows]
    playoffs.sort(key=lambda x: (not x["starter"], BASE.index(x["pos"]) if x["pos"] in BASE else 9))
    first = next((x for x in out_weeks if x["short"]), None)
    return {"weeks": out_weeks, "playoffs": playoffs, "slots": slots,
            "summary": (f"Week {first['week']}: {first['text']}" if first else
                        "Every lineup spot is covered through Week 17.")}
