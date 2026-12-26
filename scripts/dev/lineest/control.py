"""The line-estimate frame's control arm is today's estimate whatever data/line_estimate_switch.json says.
Standard library only.

frame.py scores the candidate by swapping model.Data.lines itself (LineSwap) and running the live K, DEF and team
volume code. Since the switch went on (26 Dec 2026), that code reads line_estimate.lines, which replaces every
unposted later-week line with the nested pick for the season of data/line_estimate_params.json: the control (e0,
each side's last 8 games) and every other variant then equal the pick, the season scores exactly 0 and the season
guard's pairs (guard_pairs.py) carry no difference, so the guard could never fire. force_off() makes every reader
read as off for this process only (the file is not touched); frame.py calls it on import and LineSwap checks it.
"""
from __future__ import annotations


def force_off():
    """Every reader off in this process: line_estimate.lines returns model.Data.lines' answer (the frame's swap)."""
    import line_estimate as LE
    off = {r: False for r in LE.READERS}

    def load_switch(path=None):
        return dict(off)

    load_switch.forced_off = True
    LE.load_switch = load_switch
    return LE


def is_forced_off() -> bool:
    import line_estimate as LE
    return getattr(LE.load_switch, "forced_off", False) is True and not any(LE.load_switch().values())
