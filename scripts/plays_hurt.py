"""The plays-hurt discount (owner, 23 Dec 2026, option card: "Add plays-hurt discount, then both";
reports/plays_hurt.md). OFF: derived_r6's PLAYS_HURT switch, which changes only on the owner's word, and it is read
only while PLAY_CALIB (the recalibrated chance, scripts/play_calib.py) is on too: on today's low chance the discount
alone costs listed starters (z -2.3), so it never serves without its pair. Standard library.

An RB, WR or TE listed Questionable or Doubtful who plays scores under our number for him: above it 48.1% of the
time against 51.1% for a player with no line (starter-level 46.0% against 51.8%), after the listing terms the Blend
already holds. Today's low chance of playing hides that; the recalibrated chance does not. On, this week's number
if he plays is served x (1 - d), d by his final practice line (data/plays_hurt.json, written by
scripts/dev/playshurt/params.py: full 3%, limited 6%, did not practise 10% as of 2026 Week 11), and his expected
number is that x his chance. The mean (sums, odds), next week, later weeks, unlisted players, the hurt family's
rows (not in the history it was measured on), QB, K and DEF are unchanged.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import derived_r6
import play_calib
import status as AV

ROOT = Path(__file__).resolve().parent.parent
PARAMS_PATH = ROOT / "data" / "plays_hurt.json"
SWITCH = "PLAYS_HURT"
POS = ("RB", "WR", "TE")
CELLS = ("FULL", "LIMITED", "DNP")
CLIP = 0.30                      # the registered clip: a discount, never a lift, and never over 30%
LISTED = (AV.QUESTIONABLE, AV.DOUBTFUL)
MARK = "plays_hurt"              # the values entry's record of d (the ledger's; never a page field)
FROZEN = "pregame_frozen"        # blend_live.FROZEN: rebuilt from a number the ledger froze before kickoff
_cache: dict = {}


def is_on() -> bool:
    return derived_r6.named_on(SWITCH) and play_calib.is_on()


def load(path: Path | None = None) -> dict | None:
    """The fitted table, or None when the file is missing, not a table or undated (nothing is discounted then)."""
    path = Path(path or PARAMS_PATH)
    key = str(path)
    if key not in _cache:
        try:
            p = json.loads(path.read_text())
            ok = all(isinstance(p["d"][c], (int, float)) and math.isfinite(p["d"][c]) for c in CELLS)
            _cache[key] = p if ok and play_calib.dated(p) else None    # undated: can't be checked point in time
        except (OSError, ValueError, KeyError, TypeError):
            _cache[key] = None
    return _cache[key]


def cell(practice) -> str:
    """The final practice line's cell; a listed player with no practice line reads LIMITED (the registered rule)."""
    return {"full": "FULL", "dnp": "DNP"}.get(AV.practice(practice), "LIMITED")


def in_scope(e: dict, pos: str | None) -> bool:
    """A values entry the discount serves: RB/WR/TE, a game status of Questionable or Doubtful, a chance strictly
    between 0 and 1, not the return curve's row, not the hurt family's."""
    p = e.get("p_play")
    return (pos in POS and isinstance(p, (int, float)) and 0.0 < float(p) < 1.0 and bool(e.get("status"))
            and e.get("status") != play_calib.OFF_REPORT and e.get("p_basis") != "hurt"
            and AV.category(e.get("status")) in LISTED)


def discount(e: dict, pos: str | None, params: dict) -> float:
    if not in_scope(e, pos):
        return 0.0
    return max(0.0, min(CLIP, float(params["d"][cell(e.get("practice"))])))


def apply(values: dict | None, pos_of, season: int, week: int, params: dict | None = None) -> dict | None:
    """A copy of this week's values ({sleeper id: entry}) with each in-scope entry's `healthy` x (1 - d) and `value`
    = that x his chance; d kept as `plays_hurt`. `pos_of(sleeper id)` gives the position. An entry already marked is
    left alone (the same answer however often it runs), and so is one rebuilt from the ledger's pre-kickoff number
    (`pregame_frozen`: that number was published after its discount). A missing table, or one fitted on this week or later, is
    refused: the same dict comes back."""
    params = load() if params is None else params
    if not params or not values or not play_calib.dated(params):
        return values
    fit = params.get("fitted") or {}
    if (fit.get("season"), fit.get("through_week")) >= (season, week):
        return values
    out = dict(values)
    for sid, e in values.items():
        if not isinstance(e, dict) or MARK in e or e.get(FROZEN) or not isinstance(e.get("healthy"), (int, float)):
            continue
        d = discount(e, pos_of(sid), params)
        if d <= 0.0:
            continue
        h = float(e["healthy"]) * (1.0 - d)
        out[sid] = dict(e, healthy=round(h, 2), value=round(h * float(e["p_play"]), 2), **{MARK: round(d, 4)})
    return out
