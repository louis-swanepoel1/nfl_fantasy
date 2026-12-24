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

QB and K (reports/play_calib_qb_k.md): their chance is a learned one without a report line (qb_avail's chance he
takes a snap; KickerModel.p_active), so they have their own layer, one fit per position in the same form
(data/play_calib_qbk.json; K: b0, b1, active), behind their own switch, PLAY_CALIB_QBK (on for K: owner, 24 Dec 2026, "Switch on for K"),
read only while PLAY_CALIB is on. Only a position whose registered verdict adopted has coefficients in the file (K; QB failed the
points leg and is kept under `not_served`). The served number is kept as `p_play_served`, NOT `p_play_report`: the
re-derived slight-miss cut (0.70) does not hold for a QB or K (an unlisted one 10%+ to miss sits about half the
time), so model.chance_recalibrated stays False for them and they keep today's 0.10.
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


# ---- QB and K: own layer, own switch (reports/play_calib_qb_k.md) ----------------------------------------------
QBK_PARAMS_PATH = ROOT / "data" / "play_calib_qbk.json"
QBK_SWITCH = "PLAY_CALIB_QBK"
QBK_POS = ("QB", "K")
QBK_TERMS = {"QB": COEF, "K": ("b0", "b1", "active")}
QBK_STARTER_N = {"QB": 12}       # the frame's level: active and top 12 QBs on points a game before the week
QBK_MARK = "p_play_served"       # the chance before this layer (never p_play_report: see the module's note)


def qbk_on() -> bool:
    return is_on() and derived_r6.named_on(QBK_SWITCH)


def load_qbk(path: Path | None = None) -> dict | None:
    """The fitted QB/K layers, or None when the file is missing, undated or holds no usable position. `coef` maps
    a position to its terms; a position with a missing, non-finite or falling (b1 <= 0) layer is dropped."""
    path = Path(path or QBK_PARAMS_PATH)
    key = "qbk:" + str(path)
    if key not in _cache:
        try:
            d = json.loads(path.read_text())
            _cache[key] = clean_qbk(d)
        except (OSError, ValueError, KeyError, TypeError):
            _cache[key] = None
    return _cache[key]


def clean_qbk(d: dict) -> dict | None:
    if not dated(d) or not isinstance(d.get("coef"), dict):
        return None
    coef = {}
    for pos in QBK_POS:
        c = d["coef"].get(pos)
        if (isinstance(c, dict) and all(isinstance(c.get(k), (int, float)) and math.isfinite(c[k]) for k in QBK_TERMS[pos])
                and c["b1"] > 0):
            coef[pos] = {k: float(c[k]) for k in QBK_TERMS[pos]}
    return dict(d, coef=coef) if coef else None


def chance_qbk(p: float, active: bool, starter: bool, listed: bool, coef: dict) -> float:
    """chance() for a position's own terms (a term the position does not have counts 0)."""
    if not 0.0 < p < 1.0:
        return p
    z = coef["b0"] + coef["b1"] * _logit(p) + coef.get("active", 0.0) * bool(active) \
        + coef.get("starter", 0.0) * bool(starter) + coef.get("unlisted", 0.0) * (not listed)
    return 1.0 / (1.0 + math.exp(-z))


def in_scope_qbk(r: dict, served) -> bool:
    """A QB or K row the layer serves: his position has a layer, a chance strictly between 0 and 1, not the return
    curve's row, not the hurt family's. No report line is needed (his chance is learned without one)."""
    p = r.get("p_play")
    return (r.get("pos") in served and p is not None and 0.0 < float(p) < 1.0 and r.get("status") != OFF_REPORT
            and r.get("p_basis") != "hurt" and QBK_MARK not in r)


def apply_qbk(rows: list[dict], active: set, season: int, week: int, params: dict | None = None) -> int:
    """Recalibrate the in-scope QB/K rows' p_play in place (the number before it kept as p_play_served); returns
    how many moved. A QB's p_play_roles (what his receivers read) is unchanged. A missing or undated file, or one
    fitted on this week or later, is refused: nothing moves."""
    params = load_qbk() if params is None else clean_qbk(params)
    if not params:
        return 0
    fit = params["fitted"]
    if (fit.get("season"), fit.get("through_week")) >= (season, week):
        return 0
    coef = params["coef"]
    top = set()
    if "QB" in coef:
        qs = [r for r in rows if r.get("pos") == "QB" and r.get("gsis") in active and r.get("recent") is not None]
        qs.sort(key=lambda r: (-float(r["recent"]), str(r["gsis"])))
        top = {r["gsis"] for r in qs[:QBK_STARTER_N["QB"]]}
    n = 0
    for r in rows:
        if not in_scope_qbk(r, coef):
            continue
        p = float(r["p_play"])
        g = r.get("gsis")
        q = chance_qbk(p, g in active, g in top, AV.category(r.get("status")) != AV.HEALTHY, coef[r["pos"]])
        r[QBK_MARK] = p
        r["p_play"] = round(q, 4)
        n += 1
    return n
