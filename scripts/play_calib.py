"""The served chance of playing, recalibrated for the players a fantasy team starts (owner, 23 Dec 2026, option
card: "Recalibrate the chance first"; reports/play_chance_calib.md). OFF: derived_r6's PLAY_CALIB switch, which
changes only on the owner's word. Standard library.

features.PlayProbability prices a final-report line from every QB/RB/WR/TE/K the injury report names, deep backups
and practice-squad call-ups included, so a rostered regular's chance reads low: an unlisted back or receiver with a
full final practice is served 92% and plays 98.0% (starter-level 99.8%); a Questionable, limited starter is served
68% and plays 82%. The layer is five numbers on that served chance, fitted on RB/WR/TE matrix rows 2021 on (rows
of players on a reserve list that week left out: live, Sleeper's status rules them out):

    logit(q) = b0 + b1 * logit(clip(p, 0.01, 0.99)) + b2 * active + b3 * starter + b4 * unlisted

    active    he played one of his last two weeks
    starter   active and in the top STARTER_N at his position this week on his points a game before it
    unlisted  a practice line and no game status

It serves the player's OWN chance only (the row's p_play). Teammates' roles keep p_play_roles, the pooled report
cell, so no model input moves. Not touched: a player with no line at all (p = 1), one ruled out (p = 0), the return
curve's rows ("IR (off report)"), the hurt family's chance (p_basis "hurt"), a mid-week line that isn't read, QB and K.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import derived_r6
import status as AV

ROOT = Path(__file__).resolve().parent.parent
PARAMS_PATH = ROOT / "data" / "play_calib.json"
SWITCH = "PLAY_CALIB"
POS = ("RB", "WR", "TE")
STARTER_N = {"RB": 24, "WR": 36, "TE": 12}      # the frame the layer was fitted on (a 12-team league's starters)
COEF = ("b0", "b1", "active", "starter", "unlisted")
OFF_REPORT = "IR (off report)"
_cache: dict = {}


def is_on() -> bool:
    return derived_r6.named_on(SWITCH)


def load(path: Path | None = None) -> dict | None:
    """The fitted layer, or None when the file is missing or not a layer (the caller then serves the report's chance)."""
    path = Path(path or PARAMS_PATH)
    key = str(path)
    if key not in _cache:
        try:
            d = json.loads(path.read_text())
            ok = all(isinstance(d["coef"][k], (int, float)) and math.isfinite(d["coef"][k]) for k in COEF)
            _cache[key] = d if ok and d["coef"]["b1"] > 0 and dated(d) else None   # a falling layer would reverse the report
        except (OSError, ValueError, KeyError, TypeError):
            _cache[key] = None
    return _cache[key]


def dated(d: dict) -> bool:
    """The file says what it was fitted through: integer `fitted.season` and `fitted.through_week` (an undated layer
    can't be checked point in time, so it is refused)."""
    fit = d.get("fitted") if isinstance(d, dict) else None
    return isinstance(fit, dict) and all(type(fit.get(k)) is int for k in ("season", "through_week"))


def _logit(p: float) -> float:
    p = min(0.99, max(0.01, p))
    return math.log(p / (1.0 - p))


def chance(p: float, active: bool, starter: bool, listed: bool, coef: dict) -> float:
    """The recalibrated chance of a served chance strictly between 0 and 1; 0 and 1 come back unchanged."""
    if not 0.0 < p < 1.0:
        return p
    z = coef["b0"] + coef["b1"] * _logit(p) + coef["active"] * bool(active) + coef["starter"] * bool(starter) \
        + coef["unlisted"] * (not listed)
    return 1.0 / (1.0 + math.exp(-z))


def in_scope(r: dict) -> bool:
    p = r.get("p_play")
    return (r.get("pos") in POS and p is not None and 0.0 < float(p) < 1.0 and r.get("status") != OFF_REPORT
            and r.get("p_basis") != "hurt" and not r.get("practice_midweek") and bool(r.get("status") or r.get("practice")))


def starters(rows: list[dict], active: set, starter_n: dict | None = None) -> set:
    """The gsis ids of the week's starter-level players: active, top N at the position on points a game before the
    week (`recent`), ties to the lower id (the same answer every run)."""
    n = starter_n or STARTER_N
    out = set()
    for pos in POS:
        rs = [r for r in rows if r.get("pos") == pos and r.get("gsis") in active and r.get("recent") is not None]
        rs.sort(key=lambda r: (-float(r["recent"]), str(r["gsis"])))
        out.update(r["gsis"] for r in rs[:int(n.get(pos, 0))])
    return out


def apply(rows: list[dict], active: set, season: int, week: int, params: dict | None = None,
          starter_n: dict | None = None) -> int:
    """Recalibrate the in-scope rows' p_play in place (the report's own number is kept as p_play_report); returns
    how many moved. `active`: gsis ids of players who played one of their last two weeks. A layer fitted on this
    week or later is refused (point in time), as is a missing one: nothing moves."""
    params = load() if params is None else params
    if not params or not dated(params):
        return 0
    fit = params.get("fitted") or {}
    if (fit.get("season"), fit.get("through_week")) >= (season, week):
        return 0
    top = starters(rows, active, starter_n)
    n = 0
    for r in rows:
        if not in_scope(r):
            continue
        p = float(r["p_play"])
        g = r.get("gsis")
        q = chance(p, g in active, g in top, AV.category(r.get("status")) != AV.HEALTHY, params["coef"])
        r["p_play_report"] = p
        r["p_play"] = round(q, 4)
        n += 1
    return n
