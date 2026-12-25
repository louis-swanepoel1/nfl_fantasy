"""Teammate-out list: how often a surfaced stand-in beat our number. Measured display constants, nothing else.

Derivation (reports/mate_out_list.md "Measurement", every number in reports/mate_out_list.json; pre-registered in
reports/registry/mate_out_list.jsonl, idea mate_out_beat_rate, primary served_top3, definitions in
scripts/dev/matelist/reg.py; measured 24 Dec 2026 by scripts/dev/matelist/measure.py): team-weeks 2021-26 with a
known-out teammate at spikes.KEY_SHARE (20%+ of targets for WR/TE, 40%+ of carries for RB); per event the 3
(spikes.KEY_PER_MATE) stand-ins with the highest served number (the Blend's walk-forward number); beat = his actual
fantasy points above that number, strictly; rate = beats / rows, pooled over the six seasons. Cells: group (REC =
WR and TE together, RB) x games since the teammate went out (1st; 2nd+). "from": "cell" is the cell's own rate;
"group" would mean the cell has under 40 rows and carries its group's all-games rate; "none" (rate None) a group
under 40 rows in all, whose line names no percentage. n is always the cell's own row count.

LIKELY: the registered wording rule, per group on its all-games rate: "likely to beat" may be said only when the
rate is above 50% with z >= 2 (team-game bootstrap) and no season is below 50% at z < -2. WR/TE: 59.3%, z 3.87, no
season below 50%. RB: 52.9%, z 0.74, and 2022 at 32% (z -2.09): the RB line states its rate plainly.
Never "start", never "if he plays". tests/test_mate_out_rates.py pins every value to the json.
Standard library only.
"""
from __future__ import annotations

BEAT_RATE = {
    "REC": {"1st": {"rate": 0.60, "n": 354, "from": "cell"},
            "2nd+": {"rate": 0.54, "n": 69, "from": "cell"},
            "all": {"rate": 0.59, "n": 423, "from": "cell"}},
    "RB": {"1st": {"rate": 0.54, "n": 95, "from": "cell"},
           "2nd+": {"rate": 0.51, "n": 41, "from": "cell"},
           "all": {"rate": 0.53, "n": 136, "from": "cell"}},
}
LIKELY = {"REC": True, "RB": False}
# A row says "likely" only when its own cell also clears z >= 2 (chief of staff, 25 Dec 2026, for the owner's "The
# comments/descriptions must be 100% accurate"): a narrower claim than the group rule, never a wider one. Cell z
# vs 50% (reports/mate_out_list.md): REC 1st +4.11, 2nd+ +0.53, all +3.87; RB 1st +0.73, 2nd+ +0.20, all +0.74.
LIKELY_CELL = {"REC": {"1st": True, "2nd+": False, "all": True},
               "RB": {"1st": False, "2nd+": False, "all": False}}


def group(pos):
    """"RB" for a running back, "REC" for WR and TE, None for anyone else."""
    return "RB" if pos == "RB" else "REC" if pos in ("WR", "TE") else None


def bucket(since_games):
    """1 -> "1st", 2 or more -> "2nd+", None or anything unreadable -> "all"."""
    if isinstance(since_games, bool) or not isinstance(since_games, (int, float)) or since_games != since_games:
        return "all"
    return "all" if since_games < 1 else "1st" if since_games < 2 else "2nd+"


def rate(pos, since_games=None):
    """{"rate", "n", "from"} for his group and games since the teammate went out (None or unknown: the group's
    all-games rate); None for a position outside the two groups. "rate" is None where no rate was measurable."""
    g = group(pos)
    return None if g is None else BEAT_RATE[g][bucket(since_games)]


def likely(pos, since_games=None) -> bool:
    """True only where his group may say "likely to beat" (LIKELY) and his own cell clears it too (LIKELY_CELL)."""
    g = group(pos)
    return bool(g and LIKELY.get(g) and LIKELY_CELL[g][bucket(since_games)])
