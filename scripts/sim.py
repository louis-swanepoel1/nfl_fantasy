"""Floor, ceiling and win odds (standard library only).

Per player: the board's projection says what he scores on average if he plays.
How far real results fall from it is learned, not assumed: for every player-week
since 2020 we have the board's point-in-time projection and what he actually
scored, so for each position and projection level we keep the empirical
distribution of actual / projection (100 quantiles), weighted by the data
policy (current season 50%, then 20/12/8/5/3/2%). Not playing is a separate
zero: chance of playing (p_play, from injury reports) times the small chance a
healthy-looking player still sits (learned the same way).

Per matchup: players in the same NFL game move together (a QB and his receivers
rise together; a defense falls when the QB it faces has a big day). Those
correlations are estimated from normal scores of each result under its own
distribution (sim_fit.py), and a Gaussian copula draws every lineup's players
together: one correlated normal per player, mapped through his own
distribution. Games are independent, so each game is its own small block.

    params = sim.load_params()
    sim.player_range("WR", 14.2, 0.95, params)          # {"p10", "p50", "p90", "mean"}
    sim.simulate_matchup(mine, theirs, league, n=20000, seed=7)

Fitted by scripts/sim_fit.py into data/sim_params.json (committed).

The range on a player's card (published_range) keeps the simulator's median and takes its floor
and ceiling side from data/range_params.json: the same fit on our own model's projection
(scripts/research_ranges.py params; reports/research_ranges.md). The simulations don't read it.
"""
from __future__ import annotations

import bisect
import json
import math
import random
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import lineup as LU
import status as AV

ROOT = Path(__file__).resolve().parent.parent
PARAMS_PATH = ROOT / "data" / "sim_params.json"
RANGE_PATH = ROOT / "data" / "range_params.json"   # the published range's own distributions

POSITIONS = ("QB", "RB", "WR", "TE", "K", "DEF")
ORDER = {p: i for i, p in enumerate(POSITIONS)}
NQ = 100
PROBS = [(i + 0.5) / NQ for i in range(NQ)]
# Lower edges of the projection levels each position's distribution is fitted on.
EDGES = {
    "QB": [0, 8, 12, 15, 18, 21],   # under 8 is almost always a backup
    "RB": [0, 3, 6, 9, 12, 15, 19],
    "WR": [0, 3, 6, 9, 12, 15, 19],
    "TE": [0, 3, 6, 9, 12],
    "K": [0, 7.5, 9],
    "DEF": [0, 6, 8],
}
MIN_BUCKET = 60          # rows; smaller levels merge into the one below
# The chance a player with no listing sits (`dnp`, the cap in play_prob) is learned from the rows served 99%+ to
# play. A level needs MIN_SURE_ROWS of them from MIN_SURE_SEASONS seasons (a season counts at SURE_SEASON_ROWS+),
# else it reads the position's pooled rate under the same test, else 0: a handful of rows of one season can't set
# a cap (Dec 2026, reports/sim_params_refit.md: QB 98 rows, 94 of 2020; K 32, all 2020). Stated, not derived.
MIN_SURE_ROWS = 30
MIN_SURE_SEASONS = 2
SURE_SEASON_ROWS = 5
PROJ_FLOOR = 1.0         # ratios use max(projection, 1) so tiny projections don't explode
CORR_SHRINK_N = 100      # correlation estimates shrink toward 0 by n / (n + 100)
SEASON_SHARE = [0.50, 0.20, 0.12, 0.08, 0.05, 0.03, 0.02]  # = model.SEASON_SHARE (data policy)
MAX_UNPROJECTED = 2      # more opponent starters than this without a projection: no win odds
RELEVANT = {"QB": 10.0, "RB": 5.0, "WR": 5.0, "TE": 5.0, "K": 0.0, "DEF": 0.0}
TEAM_FIX = {"LAR": "LA", "JAC": "JAX", "WSH": "WAS", "OAK": "LV", "SD": "LAC", "STL": "LA"}
# Progress of a game under way, not when it is final (that is gameclock.GAME_LENGTH, 4 h): the share
# of a game left falls linearly from 1 at kickoff to 0 at the median game's length, 3 h 05 (nflverse
# play-by-play 2024-25). On finished 2024-26 games (757 games, 13,423 player-games) this tracks the
# share of a player's points still to come better than 3 h 30 did: point error -7.7% (z -41, clustered
# by game), live-range quantile score -8.4% (z -58), pooled remaining points 0.98 of actual (3 h 30:
# 1.11), and the live range's tails 5.6% under / 4.4% over (3 h 30: 8.4% / 2.0%).
# reports/week_timing_audit.md, "J2 built"; scripts/dev/timing_audit/game_left_forms.py.
PROGRESS_HOURS = 37 / 12   # 3 h 05
# The last-resort cover (phase 2, reports/odds_doubtful_cover.md): a starter who sits with no bench
# cover is covered by the best free agent at his slot who can still be added before his game, in this
# share of the draws where he sits. Measured on this league's Sleeper lineups and transactions
# 2023-26 (research_odds_cover.py fa-share): last week's starter who then sat, with no roster player
# eligible for his slot who played, was replaced by a player added after the week's first kickoff in
# 16 of 50 cases (32%, SE 7%; left in 26). With an eligible roster player he was replaced in 152 of
# 163 (93%), the bench's 1 - lineup_dnp_factor. Used when params carry no "fa_cover_share".
FA_COVER_SHARE = 0.32
FA_POOL_PER_POS = 4      # free agents per position considered as covers (the best by expected points)

PAIR_LABELS = {
    "same:QB-WR": "QB and his WR", "same:QB-TE": "QB and his TE", "same:QB-RB": "QB and his RB",
    "same:RB-RB": "RB and RB, same team", "same:WR-WR": "WR and WR, same team", "same:RB-WR": "RB and WR, same team",
    "same:RB-TE": "RB and TE, same team", "same:WR-TE": "WR and TE, same team", "same:TE-TE": "TE and TE, same team",
    "same:QB-K": "QB and his K", "same:RB-K": "RB and his K", "same:WR-K": "WR and his K", "same:TE-K": "TE and his K",
    "same:QB-DEF": "QB and his own DEF", "same:RB-DEF": "RB and his own DEF", "same:WR-DEF": "WR and his own DEF",
    "same:TE-DEF": "TE and his own DEF", "same:K-DEF": "K and his own DEF",
    "opp:QB-QB": "QB vs QB, same game", "opp:QB-RB": "QB and opposing RB", "opp:QB-WR": "QB and opposing WR",
    "opp:QB-TE": "QB and opposing TE", "opp:RB-RB": "RB vs RB, same game", "opp:RB-WR": "RB and opposing WR",
    "opp:RB-TE": "RB and opposing TE", "opp:WR-WR": "WR vs WR, same game", "opp:WR-TE": "WR and opposing TE",
    "opp:TE-TE": "TE vs TE, same game", "opp:QB-K": "QB and opposing K", "opp:RB-K": "RB and opposing K",
    "opp:WR-K": "WR and opposing K", "opp:TE-K": "TE and opposing K", "opp:K-K": "K vs K, same game",
    "opp:QB-DEF": "DEF vs the QB it faces", "opp:RB-DEF": "DEF vs opposing RB", "opp:WR-DEF": "DEF vs opposing WR",
    "opp:TE-DEF": "DEF vs opposing TE", "opp:K-DEF": "DEF vs opposing K", "opp:DEF-DEF": "DEF vs DEF, same game",
}


def _when(x) -> datetime | None:
    if isinstance(x, str):
        try:
            return datetime.fromisoformat(x.replace("Z", "+00:00"))
        except ValueError:
            return None
    return x


def game_left(kickoff, now) -> float:
    """Share of a game still to play, by the clock: 1 before kickoff, 0 from PROGRESS_HOURS after it
    (a progress fraction; whether the game is final is gameclock's call).
    kickoff and now: datetimes or ISO strings (UTC). Unknown: 1 (not started)."""
    ko, nw = _when(kickoff), _when(now)
    if ko is None or nw is None:
        return 1.0
    return min(1.0, max(0.0, 1.0 - (nw - ko).total_seconds() / 3600.0 / PROGRESS_HOURS))


def season_share(season: int, current: int) -> float:
    back = current - season
    return SEASON_SHARE[back] if 0 <= back < len(SEASON_SHARE) else 0.0


def fit_share(season: int, current: int) -> float:
    """fit()'s season weight for the odds table (data/sim_params.json): SEASON_SHARE, always (owner, 28 Dec
    2026: "Ranges only (Recommended)"). corr_fit keeps season_share."""
    back = current - season
    return SEASON_SHARE[back] if 0 <= back < len(SEASON_SHARE) else 0.0


def range_share(season: int, current: int) -> float:
    """fit(ranges=True)'s season weight, the card range's table (data/range_params.json and every walk-forward
    scorer of the card range): the derived 0.9 a season behind derived_calib's "sim.RANGE_SEASON_SHARE" part,
    else SEASON_SHARE (off: byte-identical to fit_share)."""
    import derived_calib
    t = derived_calib.get("sim.RANGE_SEASON_SHARE", SEASON_SHARE)
    back = current - season
    return t[back] if 0 <= back < len(t) else 0.0


def nflverse_team(team: str | None) -> str | None:
    return TEAM_FIX.get(team, team) if team else team


def relevant(pos: str, proj: float) -> bool:
    """Fantasy-relevant projection (what a lineup could start): used for
    correlations and calibration so deep reserves don't dominate."""
    return proj is not None and proj >= RELEVANT.get(pos, 0.0)


# ---------------------------------------------------------------------------
# Normal distribution helpers
# ---------------------------------------------------------------------------
def norm_cdf(z: float) -> float:
    return 0.5 * math.erfc(-z / math.sqrt(2))


def norm_ppf(p: float) -> float:
    """Inverse standard normal (Acklam's rational approximation, ~1e-9)."""
    if p <= 0:
        return -math.inf
    if p >= 1:
        return math.inf
    a = (-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, 1.383577518672690e+02,
         -3.066479806614716e+01, 2.506628277459239e+00)
    b = (-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, 6.680131188771972e+01,
         -1.328068155288572e+01)
    c = (-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, -2.549732539343734e+00,
         4.374664141464968e+00, 2.938163982698783e+00)
    d = (7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00)
    lo = 0.02425
    if p < lo:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / \
               ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    if p > 1 - lo:
        q = math.sqrt(-2 * math.log(1 - p))
        return -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / \
                ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    q = p - 0.5
    r = q * q
    return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / \
           (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1)


# ---------------------------------------------------------------------------
# Fitting the distributions (point-in-time)
# ---------------------------------------------------------------------------
def weighted_quantiles(pairs: list[tuple[float, float]], probs: list[float]) -> list[float]:
    """pairs: (value, weight). Midpoint convention, linear between points."""
    pairs = sorted(pairs)
    tw = sum(w for _, w in pairs)
    pos, cum = [], 0.0
    for _, w in pairs:
        pos.append((cum + w / 2) / tw)
        cum += w
    vals = [v for v, _ in pairs]
    out = []
    for p in probs:
        i = bisect.bisect_left(pos, p)
        if i <= 0:
            out.append(vals[0])
        elif i >= len(vals):
            out.append(vals[-1])
        else:
            f = (p - pos[i - 1]) / (pos[i] - pos[i - 1]) if pos[i] > pos[i - 1] else 0.0
            out.append(vals[i - 1] + f * (vals[i] - vals[i - 1]))
    return out


def fit(rows: list[dict], season: int, week: int, ranges: bool = False) -> dict:
    """Distributions known before (season, week): every earlier season plus this
    season's earlier weeks, each season getting its data-policy share (the
    current season 50% however few weeks it has; shares renormalise when a
    season has no rows yet).

    rows: {season, week, pos, proj (if he plays), p_play, played, actual}. ranges: the card range's fit
    (data/range_params.json), season weights from range_share; else the odds' fit_share."""
    use = [r for r in rows if r.get("proj") is not None and r["pos"] in POSITIONS
           and (r["season"] < season or (r["season"] == season and r["week"] < week))]
    out = {"version": 1, "season": season, "week": week, "marginals": {}, "spread": {}, "corr": {}}
    for pos in POSITIONS:
        pr = [r for r in use if r["pos"] == pos]
        if not pr:
            continue
        count = defaultdict(int)
        for r in pr:
            count[r["season"]] += 1
        share = {s: (range_share if ranges else fit_share)(s, season) for s in count}
        tot = sum(share.values()) or 1.0
        wt = {s: share[s] / tot / count[s] for s in count}
        edges = EDGES[pos]
        groups = defaultdict(list)
        for r in pr:
            groups[bisect.bisect_right(edges, r["proj"]) - 1 if r["proj"] >= 0 else 0].append(r)
        # Merge thin levels into the one below.
        levels, carry, start = [], [], 0
        for b in range(len(edges)):
            if not carry:
                start = b
            carry.extend(groups.get(b, []))
            if sum(1 for r in carry if r["played"]) >= MIN_BUCKET:
                levels.append((edges[start], carry))
                carry = []
        if carry:
            if levels:
                lo, prev = levels.pop()
                levels.append((lo, prev + carry))
            else:
                levels.append((edges[0], carry))
        def sit_rate(rs):
            """(weighted share of the 99%+ rows that sat, enough rows to trust it)."""
            sure = [r for r in rs if r["p_play"] >= 0.99]
            per = defaultdict(int)
            for r in sure:
                per[r["season"]] += 1
            ok = len(sure) >= MIN_SURE_ROWS and sum(1 for n in per.values() if n >= SURE_SEASON_ROWS) >= MIN_SURE_SEASONS
            sw = sum(wt[r["season"]] for r in sure)
            return (sum(wt[r["season"]] for r in sure if not r["played"]) / sw if sw else 0.0), ok

        pooled, pooled_ok = sit_rate(pr)
        buckets = []
        for lo, rs in levels:
            healthy = [(r["actual"] / max(r["proj"], PROJ_FLOOR), wt[r["season"]]) for r in rs if r["played"]]
            if not healthy:
                continue
            dnp, ok = sit_rate(rs)
            if not ok:
                dnp = pooled if pooled_ok else 0.0
            hw = sum(w for _, w in healthy)
            center = sum(wt[r["season"]] * r["proj"] for r in rs if r["played"]) / hw
            buckets.append({"lo": lo, "center": round(center, 3), "n": len(healthy),
                            "q": [round(x, 4) for x in weighted_quantiles(healthy, PROBS)],
                            "dnp": round(dnp, 4)})
        out["marginals"][pos] = {"buckets": buckets, "n": len(pr)}
    return out


# ---------------------------------------------------------------------------
# One player's distribution
# ---------------------------------------------------------------------------
class Marginal:
    """A position's fitted distribution, evaluated at a projection."""

    def __init__(self, m: dict, spread: float = 1.0):
        self.b = m["buckets"]
        self.spread = spread

    def _ratio_q(self, proj: float) -> tuple[list[float], float]:
        b = self.b
        if len(b) == 1 or proj <= b[0]["center"]:
            q, dnp = b[0]["q"], b[0]["dnp"]
        elif proj >= b[-1]["center"]:
            q, dnp = b[-1]["q"], b[-1]["dnp"]
        else:
            i = next(k for k in range(1, len(b)) if proj <= b[k]["center"])
            lo, hi = b[i - 1], b[i]
            f = (proj - lo["center"]) / (hi["center"] - lo["center"])
            q = [x + f * (y - x) for x, y in zip(lo["q"], hi["q"])]
            dnp = lo["dnp"] + f * (hi["dnp"] - lo["dnp"])
        if isinstance(self.spread, (list, tuple)):      # the card range's (lo, hi): each side of the median its own
            lo, hi = self.spread
            if lo != 1.0 or hi != 1.0:
                med = (q[NQ // 2 - 1] + q[NQ // 2]) / 2
                q = [med + (lo if x < med else hi) * (x - med) for x in q]
        elif self.spread != 1.0:
            med = (q[NQ // 2 - 1] + q[NQ // 2]) / 2
            q = [med + self.spread * (x - med) for x in q]
        return q, dnp

    def healthy(self, proj: float) -> list[float]:
        """100 quantiles of his points if he plays."""
        q, _ = self._ratio_q(proj)
        s = max(proj, PROJ_FLOOR)
        return [x * s for x in q]

    def dnp(self, proj: float) -> float:
        return self._ratio_q(proj)[1]

    def cdf_healthy(self, proj: float, x: float) -> float:
        """Mid-rank probability integral transform of a healthy result."""
        q = self.healthy(proj)
        lo, hi = bisect.bisect_left(q, x), bisect.bisect_right(q, x)
        if hi > lo:
            return (lo + hi) / (2 * NQ)
        if lo == 0:
            return PROBS[0] / 2
        if lo == NQ:
            return 1 - PROBS[0] / 2
        f = (x - q[lo - 1]) / (q[lo] - q[lo - 1])
        return PROBS[lo - 1] + f * (PROBS[lo] - PROBS[lo - 1])


def _qinterp(q: list[float], u: float) -> float:
    x = u * NQ - 0.5
    if x <= 0:
        return q[0]
    if x >= NQ - 1:
        return q[-1]
    i = int(x)
    return q[i] + (x - i) * (q[i + 1] - q[i])


def play_prob(p_play: float | None, dnp: float) -> float:
    """Chance he takes the field: the injury-report estimate, capped by the
    learned chance that a player with no designation still sits."""
    p = 1.0 if p_play is None else max(0.0, min(1.0, p_play))
    return min(p, 1.0 - dnp)


def _params(params: dict | None) -> dict:
    return params if params is not None else load_params()


def _marginal(pos: str, params: dict) -> Marginal | None:
    m = params.get("marginals", {}).get(pos)
    return Marginal(m, params.get("spread", {}).get(pos, 1.0)) if m and m.get("buckets") else None


RANGE_TAUS = (0.10, 0.25, 0.50, 0.75, 0.90)


def player_quantiles(pos: str, proj: float, p_play: float | None = 1.0, params: dict | None = None,
                     taus=RANGE_TAUS, sits: dict | None = None) -> dict | None:
    """Quantiles (at `taus`) and mean of his points this week from the simulator's own
    distribution, including the chance he doesn't play (a zero). None without a distribution.
    sits: other parameters to take the chance a healthy-looking player sits from (default params)."""
    params = _params(params)
    m = _marginal(pos, params)
    if m is None or proj is None:
        return None
    q = m.healthy(proj)
    ms = (_marginal(pos, sits) if sits else None) or m
    pp = play_prob(p_play, ms.dnp(proj))
    below0 = bisect.bisect_left(q, 0.0) / NQ
    upto0 = bisect.bisect_right(q, 0.0) / NQ

    def mix(t):
        if pp <= 0:
            return 0.0
        if t < pp * below0:
            return _qinterp(q, t / pp)
        if t <= (1 - pp) + pp * upto0:
            return 0.0
        return _qinterp(q, (t - (1 - pp)) / pp)

    return {"q": [mix(t) for t in taus], "mean": pp * sum(q) / NQ, "p_play": pp}


def player_range(pos: str, proj: float, p_play: float | None = 1.0, params: dict | None = None) -> dict:
    """10th, 50th and 90th percentile and mean of his points this week,
    including the chance he doesn't play (a zero)."""
    r = player_quantiles(pos, proj, p_play, params, (0.10, 0.50, 0.90))
    if r is None:
        return {"p10": None, "p50": None, "p90": None, "mean": None}
    p10, p50, p90 = r["q"]
    return {"p10": round(p10, 2), "p50": round(p50, 2), "p90": round(p90, 2),
            "mean": round(r["mean"], 2), "p_play": round(r["p_play"], 3)}


# The card range's own spread, derived per position and side on the clean pre-kickoff rows
# (scripts/card_range_tune.py, reports/card_range_spread.md): a candidate in RANGE_SPREAD_PATH, read only while
# RANGE_SPREAD_SWITCH_PATH says {"on": true}. Off, the range table is data/range_params.json exactly as fitted
# (spread 1.0). The switch changes only on the owner's word.
RANGE_SPREAD_PATH = ROOT / "data" / "range_spread.json"
RANGE_SPREAD_SWITCH_PATH = ROOT / "data" / "range_spread_switch.json"


def range_spread_on(switch: Path | None = None) -> bool:
    """Only JSON true is on; a missing or unreadable switch is off."""
    return tune_on(switch or RANGE_SPREAD_SWITCH_PATH)


def apply_range_spread(rp: dict, cand: dict) -> dict:
    """A copy of the range table with the card's spread in place: for every position [lo, hi], lo scaling
    the results under the if-plays median (p10, p25), hi those above it (p75, p90). The distributions are
    untouched. A candidate missing a position or a side, or outside 0.5-1.5, raises ValueError."""
    sp = cand.get("spread")
    ok = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and 0.5 <= v <= 1.5   # noqa: E731
    if (not isinstance(sp, dict) or set(sp) != set(POSITIONS)
            or not all(isinstance(v, dict) and set(v) == {"lo", "hi"} and ok(v["lo"]) and ok(v["hi"])
                       for v in sp.values())):
        raise ValueError("data/range_spread.json: spread {lo, hi} for every position (0.5-1.5) is required")
    out = dict(rp)
    out["spread"] = {p: [float(sp[p]["lo"]), float(sp[p]["hi"])] for p in POSITIONS}
    out["range_spread"] = {p: {"lo": float(sp[p]["lo"]), "hi": float(sp[p]["hi"])} for p in POSITIONS}
    return out


def load_range_params(path: Path | None = None, switch: Path | None = None, spread: Path | None = None) -> dict:
    """The distributions behind the published range (data/range_params.json): sim.fit on our own
    model's walk-forward projections (scripts/research_ranges.py params). {} without the file.
    While the range-spread switch is on, the card's spread per position and side is laid over it
    (apply_range_spread); a candidate that is missing or malformed leaves the table as fitted
    (["range_spread_error"] says why, for the build's warnings)."""
    path = path or RANGE_PATH
    key = ("range", path, switch, spread)
    if key not in _CACHE:
        rp = load_params(path)
        if rp and range_spread_on(switch):
            try:
                c = json.loads((spread or RANGE_SPREAD_PATH).read_text())
                if not isinstance(c, dict):
                    raise ValueError("data/range_spread.json is not a JSON object")
                rp = apply_range_spread(rp, c)
            except (OSError, ValueError) as e:
                rp = {**rp, "range_spread_error": f"card range spread not used: {e}"}
        _CACHE[key] = rp
    return _CACHE[key]


def _r1(x: float) -> float:
    return round(round(x, 2), 1)


EXPECTED_P = 0.9        # chance of playing from which a player counts as expected to play


def _clip(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def _five(pos: str, proj: float, p_play, params: dict, rp: dict) -> list[float] | None:
    """p10, p25, p50, p75, p90: p50 and the chance of sitting from the simulator (params), the
    floor and ceiling side from the range table (rp) when it has the position; ordered."""
    base = player_quantiles(pos, proj, p_play, params)
    if base is None:
        return None
    q = list(base["q"])
    own = (player_quantiles(pos, proj, p_play, rp, sits=params)
           if (rp.get("marginals") or {}).get(pos) else None)
    if own is not None:
        q = [own["q"][0], own["q"][1], q[2], own["q"][3], own["q"][4]]
        q[1] = min(q[1], q[2])
        q[0] = min(q[0], q[1])
        q[3] = max(q[3], q[2])
        q[4] = max(q[4], q[3])
    return q


def published_range(pos: str, proj: float, p_play: float | None = 1.0, params: dict | None = None,
                    range_params: dict | None = None, shown: float | None = None,
                    healthy: float | None = None) -> dict | None:
    """The range a player's card shows: 10th, 25th, 50th, 75th and 90th percentile of his points
    this week, the chance he doesn't play included (a zero).

    The floor and ceiling side come from range_params: the simulator's kind of distribution,
    fitted on the projection we publish (our own model's), because results spread differently
    around it than around the decision matrix's (reports/research_ranges.md). The chance that a
    healthy-looking player sits stays the simulator's (params). Only the published range reads
    range_params; the matchup and league simulations draw from params. Without range_params for
    the position, every quantile is the simulator's.

    The median. Expected to play (chance of playing EXPECTED_P or more) and `shown` given (the
    number on his row, exp_pts): p50 is that number, clipped into [p25, p75], so the bar's median
    is the row's. Otherwise p50 is the simulator's.

    In doubt (chance of playing under EXPECTED_P): the keys above stay the mixture with the zero
    (its median flips to 0 near a coin flip), and two more keys describe him as the row will:
    "plays" = the five quantiles if he plays (p50 = `healthy`, his healthy number, clipped the
    same way), and "p_zero" = the chance of the zero the mixture uses (1 - chance he plays).

    Always p10 <= p25 <= p50 <= p75 <= p90. None without a distribution."""
    params = _params(params)
    rp = load_range_params() if range_params is None else range_params
    q = _five(pos, proj, p_play, params, rp)
    if q is None:
        return None
    pp = 1.0 if p_play is None else max(0.0, min(1.0, p_play))
    keys = ("p10", "p25", "p50", "p75", "p90")
    if pp >= EXPECTED_P:
        if shown is not None:
            q[2] = _clip(shown, q[1], q[3])
        return {k: _r1(v) for k, v in zip(keys, q)}
    out = {k: _r1(v) for k, v in zip(keys, q)}
    if pp > 0:
        m = _marginal(pos, params)
        h = _five(pos, proj, 1.0, _no_sit(params, pos), _no_sit(rp, pos))
        if healthy is not None:
            h[2] = _clip(healthy, h[1], h[3])
        out["plays"] = {k: _r1(v) for k, v in zip(keys, h)}
        out["p_zero"] = round(1.0 - play_prob(pp, m.dnp(proj)), 3)
    return out


def _no_sit(params: dict, pos: str) -> dict:
    """params with the position's chance that a healthy-looking player sits set to 0: the
    distribution if he plays."""
    m = (params.get("marginals") or {}).get(pos)
    if not m:
        return params
    mm = dict(m, buckets=[dict(b, dnp=0.0) for b in m["buckets"]])
    return dict(params, marginals=dict(params["marginals"], **{pos: mm}))


def _outcomes(p: dict, params: dict) -> list[tuple[float, float]] | None:
    """(points, chance) for one sim input (board_player): his healthy quantiles weighted by his
    chance of playing plus a zero; a game over is its score; under way, points so far plus the
    unplayed share. Without a distribution, None."""
    m = _marginal(p.get("pos"), params)
    actual, left = p.get("actual"), p.get("left", 0.0)
    if actual is not None and (left <= 0 or m is None or p.get("proj") is None or p.get("p_play") == 0):
        return [(float(actual), 1.0)]
    if m is None or p.get("proj") is None:
        return None
    q = m.healthy(p["proj"])
    pp = play_prob(p.get("p_play"), m.dnp(p["proj"]))
    if actual is not None:
        base = float(actual) * (1.0 - left if p.get("pos") == "DEF" else 1.0)
        return [(base + left * x, 1.0 / NQ) for x in q]
    return [(x, pp / NQ) for x in q] + [(0.0, 1.0 - pp)]


def slot_range(starter: dict, sub: dict, params: dict | None = None) -> dict | None:
    """10th, 50th and 90th percentile and mean of a lineup slot with an auto-sub behind its
    starter (scripts/model.slot_value): his points if he plays, else his sub's. Inputs as
    board_player gives them."""
    params = _params(params)
    m = _marginal(starter.get("pos"), params)
    sub_out = _outcomes(sub, params)
    if m is None or starter.get("proj") is None or not sub_out:
        return None
    q = m.healthy(starter["proj"])
    pp = play_prob(starter.get("p_play"), m.dnp(starter["proj"]))
    pairs = [(x, pp / NQ) for x in q] + [(x, (1.0 - pp) * w) for x, w in sub_out if w > 0]
    p10, p50, p90 = weighted_quantiles([pr for pr in pairs if pr[1] > 0], [0.10, 0.50, 0.90])
    return {"p10": round(p10, 1), "p50": round(p50, 1), "p90": round(p90, 1),
            "mean": round(sum(x * w for x, w in pairs), 1)}


# ---------------------------------------------------------------------------
# Cover: who plays in a starter's slot when he sits (every team, every week simulated)
# ---------------------------------------------------------------------------
# Managers don't take a zero when a starter sits: Sleeper's AutoSubs, or a manager who checks the
# news, put in a bench player. In each draw where a starter sits, a share lineup_dnp_factor of
# managers leave him in (the learned share of ruled-out starters still started: 0 points) and the
# rest start his cover, the best eligible healthy bench player (lineup.can_start on the league's
# slots, status.sub_sound). One bench player covers one starter. A starter whose game has kicked
# off is locked: no cover. A bench player whose game has kicked off is never a cover (rule 5: a
# played player can't be chosen as an auto-sub; AutoSubs set earlier in Sleeper can't be read, so
# none are assumed, as the planner does). A cover whose game kicks off before his starter's can
# only come in as an AutoSub: only where the league lets the sub play first, and within max_subs
# (rule 5's auto-subs count). No cover: the draws where he sits score 0.
def cover_plan(starters: list[dict], bench: list[dict], settings: dict | None = None,
               used: int = 0) -> dict:
    """{starter key: bench key}. starters: {key, slot, sit (his chance of sitting), ko, locked};
    bench: sound candidates {key, pos, worth (his expected points as a sub), ko, locked}; a locked
    one (his game has kicked off) is never taken.
    Pairs are taken best first on sit x worth (the points the cover wins back), each starter and
    each bench player once. settings: the league's "settings" (max_subs,
    sub_start_time_eligibility, read by model's one reading of them); used: AutoSubs already set."""
    import model            # the one reading of the league's AutoSub settings (lazy: model imports sim)
    allowed = model.auto_subs_allowed(settings)
    first_ok = allowed > 0 and not model.sub_must_not_play_first(settings)
    pairs = []
    for s in starters:
        if s.get("locked") or (s.get("sit") or 0) <= 0:
            continue
        ko_s = _when(s.get("ko"))
        for b in bench:
            if b.get("locked") or (b.get("worth") or 0) <= 0 or not LU.can_start(b.get("pos"), s["slot"]):
                continue
            ko_b = _when(b.get("ko"))
            manual = ko_s is None or ko_b is None or ko_b >= ko_s
            if manual or first_ok:
                pairs.append((s["sit"] * b["worth"], manual, s["key"], b["key"]))
    pairs.sort(key=lambda x: (-x[0], not x[1], str(x[2]), str(x[3])))
    out, taken, autos = {}, set(), used
    for _, manual, sk, bk in pairs:
        if sk in out or bk in taken:
            continue
        if not manual:
            if autos >= allowed:
                continue
            autos += 1
        out[sk] = bk
        taken.add(bk)
    return out


def fa_cover_plan(starters: list[dict], free_agents: list[dict]) -> dict:
    """{starter key: free agent key}: the last-resort cover for starters with no bench cover.
    starters: {key, slot, sit, ko, out_now, locked}; free_agents: candidates the caller has
    found addable before their own kickoff (waivers.addable_before) {key, pos, worth, ko}.
    A free agent fits a slot as a bench player would (lineup.can_start). His game must kick off
    no earlier than the starter's (the manager adds him on the news), unless the starter is
    already ruled out (out_now), when any game still to come will do. One free agent covers one
    starter of a team; pairs are taken best first on sit x worth, as cover_plan's."""
    pairs = []
    for s in starters:
        if s.get("locked") or (s.get("sit") or 0) <= 0:
            continue
        ko_s = _when(s.get("ko"))
        for f in free_agents:
            if (f.get("worth") or 0) <= 0 or not LU.can_start(f.get("pos"), s["slot"]):
                continue
            ko_f = _when(f.get("ko"))
            if s.get("out_now") or ko_s is None or ko_f is None or ko_f >= ko_s:
                pairs.append((s["sit"] * f["worth"], s["key"], f["key"]))
    pairs.sort(key=lambda x: (-x[0], str(x[1]), str(x[2])))
    out, taken = {}, set()
    for _, sk, fk in pairs:
        if sk in out or fk in taken:
            continue
        out[sk] = fk
        taken.add(fk)
    return out


def fa_share(params: dict | None) -> float:
    """The share of a sitting starter's draws his free-agent cover plays (FA_COVER_SHARE)."""
    return max(0.0, min(1.0, float(_params(params).get("fa_cover_share", FA_COVER_SHARE))))


def top_free_agents(cands: list[dict], params: dict | None = None, per_pos: int = FA_POOL_PER_POS) -> list[dict]:
    """The best per_pos sound free agents at each position (sim inputs) by expected points."""
    params = _params(params)
    by_pos = defaultdict(list)
    for c in cands:
        if c.get("pos") in ORDER and c.get("proj") is not None and AV.sub_sound(c.get("status"), c.get("p_play")):
            by_pos[c["pos"]].append((_expected(c, params), str(c.get("id")), c))
    out = []
    for pos in sorted(by_pos):
        out.extend(c for _, _, c in sorted(by_pos[pos], key=lambda x: (-x[0], x[1]))[:per_pos])
    return out


def _expected(p: dict, params: dict) -> float:
    """A sim input's expected points (his chance of playing included; a locked game as known)."""
    out = _outcomes(p, params)
    return sum(x * w for x, w in out) if out else 0.0


def attach_covers(lineup: list[dict], bench: list[dict], params: dict | None = None,
                  settings: dict | None = None, free_agents: list[dict] | None = None) -> list[dict]:
    """Give each starter in `lineup` (sim inputs with "slot") who may sit his cover from `bench`
    (sound sim inputs: the caller's filter): p["sub"] and p["sub_share"] = 1 - lineup_dnp_factor.
    A starter that already has an auto-sub (rule 5, p["sub"]) keeps it at share 1 and counts
    against max_subs. Every starter still to play is marked "cover": simulate_matchup then takes
    his raw chance of playing, since the cover (or the zero without one) stands for the managers
    who bench him. free_agents: sim inputs (with "ko") the caller found addable before their game
    (waivers.addable_before): a starter left without a bench cover takes the best one who fits his
    slot (fa_cover_plan), in fa_share of the draws where he sits (p["sub_fa"]). Returns lineup."""
    params = _params(params)
    share = max(0.0, 1.0 - params.get("lineup_dnp_factor", 1.0))
    taken = {p["sub"].get("id") for p in lineup if p.get("sub")}
    used = sum(1 for p in lineup if p.get("sub"))
    st, bn = [], []
    for k, p in enumerate(lineup):
        if "actual" in p:
            continue                     # kicked off: locked
        p["cover"] = True
        m = _marginal(p.get("pos"), params)
        if p.get("sub") or not p.get("slot") or m is None or p.get("proj") is None:
            continue
        st.append({"key": k, "slot": p["slot"], "ko": p.get("ko"),
                   "sit": 1.0 - play_prob(p.get("p_play"), m.dnp(p["proj"]))})
    for j, b in enumerate(bench):
        if b.get("id") in taken:
            continue
        bn.append({"key": j, "pos": b.get("pos"), "worth": _expected(b, params), "ko": b.get("ko"),
                   "locked": "actual" in b})
    for k, j in cover_plan(st, bn, settings, used).items():
        lineup[k]["sub"] = bench[j]
        lineup[k]["sub_share"] = share
    if free_agents:
        left = [{**s_, "out_now": lineup[s_["key"]].get("p_play") == 0}
                for s_ in st if not lineup[s_["key"]].get("sub")]
        mine = {p.get("id") for p in lineup} | {(p.get("sub") or {}).get("id") for p in lineup}
        fa = [{"key": j, "pos": f.get("pos"), "worth": _expected(f, params), "ko": f.get("ko")}
              for j, f in enumerate(free_agents) if f.get("id") not in mine and "actual" not in f]
        fs = fa_share(params)
        for k, j in fa_cover_plan(left, fa).items():
            lineup[k]["sub"] = free_agents[j]
            lineup[k]["sub_share"] = fs
            lineup[k]["sub_fa"] = True
    return lineup


# ---------------------------------------------------------------------------
# Correlations
# ---------------------------------------------------------------------------
def pair_key(a: dict, b: dict) -> str | None:
    """Which correlation applies to two players (dicts with pos, team, opp)."""
    if a["pos"] not in ORDER or b["pos"] not in ORDER or not a.get("team") or not b.get("team"):
        return None
    pa, pb = sorted((a["pos"], b["pos"]), key=ORDER.get)
    if a["team"] == b["team"]:
        return f"same:{pa}-{pb}"
    if a["team"] == b.get("opp") or b["team"] == a.get("opp"):
        return f"opp:{pa}-{pb}"
    return None


def cholesky(c: list[list[float]]) -> list[list[float]] | None:
    n = len(c)
    L = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            s = c[i][j] - sum(L[i][k] * L[j][k] for k in range(j))
            if i == j:
                if s <= 1e-10:
                    return None
                L[i][i] = math.sqrt(s)
            else:
                L[i][j] = s / L[j][j]
    return L


def jacobi_eigen(a: list[list[float]], sweeps: int = 60) -> tuple[list[float], list[list[float]]]:
    """Eigenvalues and eigenvectors (columns) of a symmetric matrix."""
    n = len(a)
    a = [row[:] for row in a]
    v = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    for _ in range(sweeps):
        off = sum(a[i][j] ** 2 for i in range(n) for j in range(n) if i != j)
        if off < 1e-18:
            break
        for p in range(n - 1):
            for q in range(p + 1, n):
                if abs(a[p][q]) < 1e-15:
                    continue
                theta = (a[q][q] - a[p][p]) / (2 * a[p][q])
                t = (1 if theta >= 0 else -1) / (abs(theta) + math.sqrt(theta * theta + 1))
                c = 1 / math.sqrt(t * t + 1)
                s = t * c
                for k in range(n):
                    akp, akq = a[k][p], a[k][q]
                    a[k][p], a[k][q] = c * akp - s * akq, s * akp + c * akq
                for k in range(n):
                    apk, aqk = a[p][k], a[q][k]
                    a[p][k], a[q][k] = c * apk - s * aqk, s * apk + c * aqk
                for k in range(n):
                    vkp, vkq = v[k][p], v[k][q]
                    v[k][p], v[k][q] = c * vkp - s * vkq, s * vkp + c * vkq
    return [a[i][i] for i in range(n)], v


def nearest_psd(c: list[list[float]], eps: float = 1e-4, rounds: int = 20) -> list[list[float]]:
    """A valid correlation matrix close to c: clip negative eigenvalues, put
    ones back on the diagonal, repeat until Cholesky succeeds (Higham-style)."""
    n = len(c)
    m = [row[:] for row in c]
    for _ in range(rounds):
        if cholesky(m) is not None:
            return m
        w, v = jacobi_eigen(m)
        w = [max(x, eps) for x in w]
        m = [[sum(v[i][k] * w[k] * v[j][k] for k in range(n)) for j in range(n)] for i in range(n)]
        d = [math.sqrt(m[i][i]) for i in range(n)]
        m = [[1.0 if i == j else m[i][j] / (d[i] * d[j]) for j in range(n)] for i in range(n)]
    # Last resort: shrink toward independence until it factors.
    for _ in range(100):
        if cholesky(m) is not None:
            break
        m = [[1.0 if i == j else m[i][j] * 0.9 for j in range(n)] for i in range(n)]
    return m


# ---------------------------------------------------------------------------
# Matchup simulation
# ---------------------------------------------------------------------------
ZMAX, ZSTEP = 6.0, 0.02
ZN = int(2 * ZMAX / ZSTEP) + 1


def _table(q: list[float]) -> list[float]:
    """Points at each z on a grid: his healthy quantile function through Phi."""
    return [_qinterp(q, norm_cdf(-ZMAX + i * ZSTEP)) for i in range(ZN)]


def _quantile(xs: list[float], p: float) -> float:
    s = sorted(xs)
    k = p * (len(s) - 1)
    i = int(k)
    return s[i] + (k - i) * (s[min(i + 1, len(s) - 1)] - s[i])


def _sim_input(p: dict, params: dict, dnp_factor: float) -> dict | None:
    """One player's points table (his points at each z) and chance of a non-zero."""
    m = _marginal(p.get("pos"), params)
    actual, left = p.get("actual"), p.get("left", 0.0)
    if actual is not None and (left <= 0 or m is None or p.get("proj") is None or p.get("p_play") == 0):
        # Game over, or a locked starter ruled out (inactive, or hurt in the game): what he has is final.
        return {**p, "table": [float(actual)] * ZN, "pp": 1.0}
    if m is None or p.get("proj") is None:
        return None
    q = m.healthy(p["proj"])
    # Only this share of would-be zeros reaches a final lineup: before his kickoff a manager can
    # still bench a ruled-out starter (learned on 2025 final lineups, sim_fit.tune). The same
    # number holds at lock for a starter not known to be out, since the fit was on locked lineups,
    # so the odds don't jump at kickoff.
    pp = 1.0 - (1.0 - play_prob(p.get("p_play"), m.dnp(p["proj"]))) * dnp_factor
    if actual is None:
        return {**p, "table": _table(q), "pp": pp}
    # Game under way (locked): points so far plus the unplayed share of his distribution; once
    # he has scored he's playing. A DEF's live score isn't cumulative (points-allowed tiers start
    # at the top), so it moves from his distribution toward the live score as the game runs.
    base = float(actual) * (1.0 - left if p.get("pos") == "DEF" else 1.0)
    return {**p, "table": [base + left * x for x in _table(q)], "pp": 1.0 if actual else pp}


def simulate_matchup(mine: list[dict], theirs: list[dict], league: list[list[dict]] | None = None,
                     n: int = 20000, seed: int = 7, params: dict | None = None,
                     league_ids: list | None = None, pairs: list | None = None) -> dict:
    """Win odds for my lineup against theirs from n simulated weeks.

    Each player: {pos, team, opp, proj (points if he plays), p_play}, optional
    "id" (the same id in two lineups is one player). `league`: every team's
    lineup this week (mine and theirs may be included); with it, also the
    chance of beating the league median.

    A starter whose game has kicked off is locked: "actual" is his points so far and
    "left" the share of his game still to play (0, or no "left", once it's final).

    league_ids (parallel to `league`) and pairs ([(id, id), ...]): also every listed game's win chance and
    each team's chance of beating the median, from the same draws (out["league_games"], for the prediction
    ledger's calibration grading); the numbers above are unchanged by them."""
    params = _params(params)
    corr = params.get("corr", {})
    dnp_factor = params.get("lineup_dnp_factor", 1.0)
    teams = [mine, theirs]
    where = []      # league entry -> its index in teams
    for lu in league or []:
        if lu is mine or lu == mine:
            where.append(0)
            continue
        if lu is theirs or lu == theirs:
            where.append(1)
            continue
        where.append(len(teams))
        teams.append(lu)
    # One variable per distinct player.
    var, var_teams = [], []
    index = {}
    subs = []    # (the auto-sub's sim input, his starter's variable, the team)
    for t, lu in enumerate(teams):
        for k, p in enumerate(lu):
            key = p.get("id") or ("anon", t, k)
            if key not in index:
                # A starter with an auto-sub (model.slot_value): every would-be zero is the sub's points,
                # since Sleeper puts the sub in whenever he's inactive (no manager needed: no dnp_factor).
                # A lineup that went through attach_covers ("cover"): his raw chance too, since his
                # cover (sub_share of the draws where he sits) or the zero stands for the managers.
                row = _sim_input(p, params, 1.0 if p.get("sub") or p.get("cover") else dnp_factor)
                if row is None:
                    continue
                index[key] = len(var)
                var.append(row)
                var_teams.append([])
                sub = _sim_input(p["sub"], params, 1.0) if p.get("sub") else None
                if sub is not None:
                    subs.append((sub, index[key], t, p.get("sub_share", 1.0)))
            var_teams[index[key]].append(t)
    # The subs come after every lineup player (last in their game's block) and draw from a stream of
    # their own, so setting an auto-sub moves nobody else's simulated points: the other team's numbers
    # and the rest of my lineup are the same draws with or without it.
    gates = {}   # a sub's variable -> (his starter's variable, the team, the share of sits he covers)
    for sub, s_i, t, share in subs:
        gates[len(var)] = (s_i, t, share)
        var.append(sub)
        var_teams.append([])
    played, gated = {g[0]: None for g in gates.values()}, {}
    # Block by NFL game.
    blocks = defaultdict(list)
    for i, p in enumerate(var):
        g = tuple(sorted(x for x in (p.get("team"), p.get("opp")) if x)) or ("?", i)
        blocks[g].append(i)
    rnd = random.Random(seed)
    rnd_sub = random.Random(seed + 1)
    totals = [[0.0] * n for _ in teams]
    hi = ZN - 1
    inv = 1 / ZSTEP
    for g in sorted(blocks, key=str):
        idx = blocks[g]
        c = [[1.0 if a == b else corr.get(pair_key(var[a], var[b]) or "", 0.0) for b in idx] for a in idx]
        L = cholesky(c) or cholesky(nearest_psd(c))
        eps = [[(rnd_sub if i in gates else rnd).gauss(0.0, 1.0) for _ in range(n)] for i in idx]
        for a, i in enumerate(idx):
            p = var[i]
            z = [L[a][0] * x for x in eps[0]]
            for b in range(1, a + 1):
                lab = L[a][b]
                if lab:
                    z = [x + lab * y for x, y in zip(z, eps[b])]
            tab = p["table"]
            pts = [tab[min(hi, max(0, int((x + ZMAX) * inv + 0.5)))] for x in z]
            if p["pp"] < 1.0:
                pp = p["pp"]
                if i in played:      # a starter with an auto-sub: remember when he sat
                    mask = [rnd.random() < pp for _ in pts]
                    played[i] = mask
                    pts = [x if m else 0.0 for x, m in zip(pts, mask)]
                else:
                    r = rnd_sub if i in gates else rnd
                    pts = [x if r.random() < pp else 0.0 for x in pts]
            if i in gates:
                gated[i] = pts
            for t in var_teams[i]:
                tt = totals[t]
                totals[t] = [x + y for x, y in zip(tt, pts)]
    for i, (s, t, share) in gates.items():      # each sub's points where his starter sat
        if played[s] is None:
            continue
        if share >= 1.0:                          # an auto-sub: in whenever his starter sits
            totals[t] = [x + (0.0 if m else y) for x, y, m in zip(totals[t], gated[i], played[s])]
        else:                                     # a cover: in for the managers who bench him
            totals[t] = [x + (0.0 if m or rnd_sub.random() >= share else y)
                         for x, y, m in zip(totals[t], gated[i], played[s])]
    me, them = totals[0], totals[1]
    wins = sum(1.0 if a > b else 0.5 if a == b else 0.0 for a, b in zip(me, them))
    out = {"win_prob": round(wins / n, 4), "n": n, "seed": seed,
           "my_mean": round(sum(me) / n, 1), "their_mean": round(sum(them) / n, 1),
           "my_p10": round(_quantile(me, 0.1), 1), "my_p50": round(_quantile(me, 0.5), 1),
           "my_p90": round(_quantile(me, 0.9), 1), "their_p10": round(_quantile(them, 0.1), 1),
           "their_p50": round(_quantile(them, 0.5), 1), "their_p90": round(_quantile(them, 0.9), 1)}
    if league:
        k = len(teams)
        beat = beat2 = 0
        for s in range(n):
            col = sorted(totals[t][s] for t in range(k))
            med = (col[(k - 1) // 2] + col[k // 2]) / 2
            beat += me[s] > med
            beat2 += them[s] > med
        out["beat_median_prob"] = round(beat / n, 4)
        out["their_beat_median_prob"] = round(beat2 / n, 4)
        out["league_teams"] = k
        if league_ids and pairs and len(league_ids) == len(where):
            out["league_games"] = league_games(totals, dict(zip(league_ids, where)), pairs, n)
    return out


def playoff_week(settings: dict | None, week) -> bool:
    """A playoff week (playoff_week_start on, from the league's settings); False when either is unknown."""
    try:
        return week is not None and int(week) >= int((settings or {}).get("playoff_week_start") or 99)
    except (TypeError, ValueError):
        return False


def league_games(totals: list[list[float]], index: dict, pairs: list, n: int) -> list[dict]:
    """Every game's win chance (the first team's) and each side's chance of beating the league median, from
    one simulation's totals (teams' draws in the same weeks). index: {team id: row of totals}."""
    k = len(totals)
    beats = [0] * k
    for s in range(n):
        col = sorted(totals[t][s] for t in range(k))
        med = (col[(k - 1) // 2] + col[k // 2]) / 2
        for t in range(k):
            beats[t] += totals[t][s] > med
    out = []
    for a, b in pairs:
        if a not in index or b not in index:
            continue
        ta, tb = totals[index[a]], totals[index[b]]
        wins = sum(1.0 if x > y else 0.5 if x == y else 0.0 for x, y in zip(ta, tb))
        out.append({"a": a, "b": b, "a_win_prob": round(wins / n, 4),
                    "a_mean": round(sum(ta) / n, 1), "b_mean": round(sum(tb) / n, 1),
                    "a_beat_median_prob": round(beats[index[a]] / n, 4),
                    "b_beat_median_prob": round(beats[index[b]] / n, 4)})
    return out


# ---------------------------------------------------------------------------
# Parameters and the board
# ---------------------------------------------------------------------------
_CACHE: dict = {}


# The three tuned settings derived on the clean pre-kickoff rows (scripts/sim_tune.py, reports/sim_tune_clean.md):
# a candidate in TUNED_PATH, read only while TUNE_SWITCH_PATH says {"on": true}. Off, the live parameters are
# data/sim_params.json exactly as fitted. The switch changes only on the owner's word.
TUNED_PATH = ROOT / "data" / "sim_params_tuned.json"
TUNE_SWITCH_PATH = ROOT / "data" / "sim_tune_switch.json"


def tune_on(switch: Path | None = None) -> bool:
    """Only JSON true is on; a missing or unreadable switch is off."""
    try:
        return json.loads((switch or TUNE_SWITCH_PATH).read_text()).get("on") is True
    except (OSError, ValueError, AttributeError):
        return False


def apply_tuned(params: dict, tuned: dict) -> dict:
    """A copy of params with the tuned settings in place: spread per position, lineup_dnp_factor, and the
    correlations rescaled from the scale they were written at (fitted.corr_scale) to the tuned corr_scale.
    The distributions (marginals) are untouched. A tuned file missing any of the three raises ValueError."""
    spread, factor, scale = tuned.get("spread"), tuned.get("lineup_dnp_factor"), tuned.get("corr_scale")
    if (not isinstance(spread, dict) or set(spread) != set(POSITIONS)
            or not all(isinstance(v, (int, float)) and not isinstance(v, bool) and 0.5 <= v <= 1.5 for v in spread.values())
            or isinstance(factor, bool) or not isinstance(factor, (int, float)) or not 0.0 <= factor <= 1.0
            or isinstance(scale, bool) or not isinstance(scale, (int, float)) or not 0.0 <= scale <= 3.0):
        raise ValueError("data/sim_params_tuned.json: spread for every position (0.5-1.5), lineup_dnp_factor (0-1) "
                         "and corr_scale (0-3) are all required")
    out = dict(params)
    out["spread"] = {p: float(spread[p]) for p in POSITIONS}
    out["lineup_dnp_factor"] = float(factor)
    was = (params.get("fitted") or {}).get("corr_scale", 1.0) or 1.0
    if scale != was:
        out["corr"] = {k: round(v * scale / was, 4) for k, v in (params.get("corr") or {}).items()}
    out["tuned"] = {"spread": out["spread"], "lineup_dnp_factor": out["lineup_dnp_factor"], "corr_scale": float(scale)}
    return out


def load_params(path: Path | None = None, switch: Path | None = None, tuned: Path | None = None) -> dict:
    """The simulator's parameters. The live file (no path) takes the tuned settings while the switch is on; a
    tuned file that is missing or malformed leaves the fitted parameters as they are (params["tune_error"] says
    why, for the build's warnings). Any other path is read as it is."""
    live = path is None and switch is None and tuned is None
    overlay = live or switch is not None or tuned is not None
    path = path or PARAMS_PATH
    # The live read and an explicit read of the same file are different values while the switch is on:
    # never one cache entry (whichever came first would otherwise serve both).
    key = ("live", path) if live else (path, switch, tuned) if overlay else path
    if key not in _CACHE:
        p = json.loads(path.read_text()) if path.exists() else {}
        if p and overlay and tune_on(switch):
            try:
                t = json.loads((tuned or TUNED_PATH).read_text())
                if not isinstance(t, dict):
                    raise ValueError("data/sim_params_tuned.json is not a JSON object")
                p = apply_tuned(p, t)
            except (OSError, ValueError) as e:
                p = {**p, "tune_error": f"tuned simulator settings not used: {e}"}
        _CACHE[key] = p
    return _CACHE[key]


def board_player(p: dict, now=None) -> dict | None:
    """A board player as a simulation input (None on a bye or without a projection).
    now: the board's time, for how much of a game under way is left."""
    if p.get("bye") or p.get("pos") not in ORDER:
        return None
    # The mean (before the median offset): ranges and team totals are fitted on it.
    proj = next((p[k] for k in ("mean_pts", "healthy_pts", "exp_pts") if p.get(k) is not None), None)
    if proj is None:
        return None
    pp = p.get("p_play")
    if pp is None:
        pp = 0.0 if AV.is_out_now((p.get("injury") or {}).get("status")) else 1.0
    out = {"id": p["id"], "pos": p["pos"], "team": p.get("team"), "opp": p.get("opp"), "proj": proj, "p_play": pp}
    left = 0.0 if p.get("game_state") == "final" else game_left(p.get("kickoff_utc"), now)
    # Locked: his points so far. A game under way without a clock (kickoff or now unknown)
    # keeps the pre-game projection.
    if p.get("game_state") in ("final", "live") and p.get("actual_pts") is not None and left < 1.0:
        out["actual"] = float(p["actual_pts"])
        out["left"] = left
        if AV.is_out_now((p.get("injury") or {}).get("status")):
            out["p_play"] = 0.0                       # ruled out after kickoff: no more points
    return out


def median_week(settings: dict | None, week) -> bool:
    """Does this week have a median game? Sleeper's league_average_match is a regular-season game:
    playoff weeks (playoff_week_start on) are bracket games only, so no "to top the median" there.
    Settings without the key (a library call) keep the median."""
    st = settings or {}
    if "league_average_match" in st and not st["league_average_match"]:
        return False
    return week is None or int(week) < int(st.get("playoff_week_start") or 15)


def matchup_block(board: dict, matchups: list[dict], values: dict, sleeper_players: dict,
                  team_opp: dict | None = None, names: dict | None = None, fallback: dict | None = None,
                  params: dict | None = None, n: int = 20000, seed: int = 7,
                  done_teams: set | None = None, kickoffs: dict | None = None, now=None,
                  range_params: dict | None = None, league: dict | None = None,
                  waiver_timing: dict | None = None) -> dict | None:
    """Fill players[].range in `board` (published_range; range_params default data/range_params.json)
    and return the "matchup" block. The simulation itself reads only `params`.

    matchups: Sleeper /league/{id}/matchups/{week} (every roster's starters, matchup_id).
    values: decision-matrix values by Sleeper id ({"healthy", "p_play"}, as matrix.live returns).
    sleeper_players: /players/nfl (position and team for the other teams' starters).
    team_opp: {nflverse team: opponent} this week (correlations need to know who plays whom).
    names: {roster_id: team name}. fallback: {Sleeper id: points} for starters the matrix lacks.
    done_teams: teams whose game is final. kickoffs: {nflverse team: kickoff (UTC)} this week and
    now (default the board's generated_at): which games are under way and how much is left;
    without kickoffs, the board's own players' kickoffs (their games and opponents) are used.
    My side is the board's suggested lineup; every other team is as set in Sleeper.
    league: /league/{id} (roster_positions, settings): with it, every team's starter who may sit
    is covered by his best bench player in the draws where he sits (attach_covers); with no bench
    cover, by the best free agent (a valued player on no roster) who fits his slot and can still be
    added before his game (waivers.addable_before on waiver_timing, default the board's
    waivers.timing), in fa_share of those draws."""
    params = _params(params)
    if not params.get("marginals"):
        return None
    for p in board.get("players", []):
        sp = board_player(p)
        if (p.get("pregame") or {}).get("range"):
            p["range"] = p["pregame"]["range"]      # his game kicked off: the range published before it
        elif sp:
            r = published_range(sp["pos"], sp["proj"], sp["p_play"], params, range_params,
                                shown=p.get("exp_pts"), healthy=p.get("healthy_pts"))
            if r:
                p["range"] = r
    full_schedule = bool(team_opp)
    team_opp = dict(team_opp or {})
    for p in board.get("players", []):
        if p.get("team") and p.get("opp"):
            team_opp.setdefault(p["team"], p["opp"])
    by_id = {p["id"]: p for p in board.get("players", [])}
    my_rid = (board.get("team") or {}).get("roster_id")
    now = now or board.get("generated_at")
    mine = []
    for l in board.get("lineup", []):
        x = board_player(by_id[l["player_id"]], now) if l.get("player_id") in by_id else None
        if x:
            x["slot"], x["ko"] = l.get("slot"), by_id[x["id"]].get("kickoff_utc")
            mine.append(x)
    # This week's auto-subs (model.attach_slot_values): the sub plays when his starter sits.
    for x in mine:
        sv = by_id[x["id"]].get("slot_value") or {}
        sub = board_player(by_id[sv["sub_id"]], now) if sv.get("sub_id") in by_id else None
        if sub and "actual" not in x:
            x["sub"] = sub
            r = slot_range(board_player(by_id[x["id"]]), sub, params)
            if r:
                sv["range"] = r
    # Every other starter who may sit: his best sound bench player covers him (attach_covers).
    slots = LU.starting_slots((league or {}).get("roster_positions")) if league else []
    settings = (league or {}).get("settings") or {}
    if slots:
        import model     # status.sub_sound on a board player (hurt_pending included)
        on = {l.get("player_id") for l in board.get("lineup", [])}
        bench = []
        for p in board.get("players", []):
            if p["id"] in on or p.get("on_ir") or not model.sub_sound(p):
                continue
            b = board_player(p, now)
            if b:
                b["ko"] = p.get("kickoff_utc")
                bench.append(b)
        my_bench = bench
    # Share of each team's game still to play (1 = not started, 0 = final).
    if kickoffs is None:
        kickoffs = {}
        for p in board.get("players", []):
            if p.get("team") and p.get("kickoff_utc"):
                kickoffs.setdefault(p["team"], p["kickoff_utc"])
                if p.get("opp"):
                    kickoffs.setdefault(p["opp"], p["kickoff_utc"])
    left = {t: game_left(ko, now) for t, ko in kickoffs.items()}
    left.update({t: 0.0 for t in done_teams or ()})
    unprojected = []
    free_agents = []
    if slots:
        # The last-resort cover: valued players on no roster whose game is still to come and who
        # can be added before it (the waiver rules' timing, waivers.addable_before).
        import waivers
        tm = waiver_timing if waiver_timing is not None else (board.get("waivers") or {}).get("timing")
        rostered = {pid for m in matchups for pid in (m.get("players") or []) if pid}
        rostered |= {p["id"] for p in board.get("players", [])}
        cands = []
        for pid, v in (values or {}).items():
            if pid in rostered or not v:
                continue
            sp = sleeper_players.get(pid, {})
            pos = sp.get("position") or ("DEF" if str(pid).isalpha() else None)
            team = nflverse_team(sp.get("team") or (pid if pos == "DEF" else None))
            proj = v.get("mean", v.get("healthy"))
            if pos not in ORDER or not team or proj is None or (full_schedule and team not in team_opp):
                continue
            ko = kickoffs.get(team)
            if left.get(team, 1.0) < 1.0 or not waivers.addable_before(ko, now, tm):
                continue
            cands.append({"id": pid, "pos": pos, "team": team, "opp": team_opp.get(team), "proj": proj,
                          "p_play": v.get("p_play", 1.0), "ko": ko,
                          "status": AV.more_serious(v.get("status"), sp.get("injury_status"))})
        free_agents = top_free_agents(cands, params)
        attach_covers(mine, my_bench, params, settings, free_agents)

    def row_for(m: dict, pid: str, bench: bool = False):
        """One of a team's players as a simulation input: the row, "bye", or None (unknown)."""
        sp = sleeper_players.get(pid, {})
        pos = sp.get("position") or ("DEF" if pid.isalpha() else None)
        team = nflverse_team(sp.get("team") or (pid if pos == "DEF" else None))
        if full_schedule and team and team not in team_opp:
            return "bye"  # on bye: a known zero
        v = values.get(pid)
        proj = v.get("mean", v["healthy"]) if v else (None if bench else (fallback or {}).get(pid))
        pp = v.get("p_play", 1.0) if v else (0.0 if AV.is_out_now(sp.get("injury_status")) else 1.0)
        started = left.get(team, 1.0) < 1.0
        if pos not in ORDER or not team or (proj is None and not started):
            return None
        if bench:
            # A cover must be sound (status.sub_sound): no listing, here or on Sleeper, and 50%+.
            st = AV.more_serious((v or {}).get("status"), sp.get("injury_status"))
            if proj is None or not AV.sub_sound(st, pp):
                return None
        row = {"id": pid, "pos": pos, "team": team, "opp": team_opp.get(team), "proj": proj, "p_play": pp,
               "ko": kickoffs.get(team)}
        if started:
            # Kicked off, so locked: points so far (Sleeper's live score), and a starter
            # Sleeper now lists as out (inactive, or hurt in the game) adds nothing more.
            # Without a projection, his points so far are all we count.
            row["actual"] = float((m.get("players_points") or {}).get(pid) or 0.0)
            row["left"] = left[team]
            if AV.is_out_now(sp.get("injury_status")):
                row["p_play"] = 0.0
        return row

    def lineup(m: dict, missing: list) -> tuple[list[dict], int]:
        """A team's Sleeper starters as simulation inputs, and how many starters it has. With the
        league's slots, each starter who may sit is covered by his best bench player (attach_covers)."""
        out, count = [], 0
        starters = m.get("starters") or []
        for i, pid in enumerate(starters):
            if not pid or pid == "0":
                continue
            count += 1
            row = row_for(m, pid)
            if row == "bye":
                continue
            if row is None:
                missing.append(pid)
                continue
            if slots and len(starters) == len(slots):
                row["slot"] = slots[i]       # Sleeper's starters follow the league's starting slots
            out.append(row)
        if slots:
            on = set(starters)
            bench = [r for r in (row_for(m, pid, bench=True) for pid in m.get("players") or [] if pid not in on)
                     if isinstance(r, dict)]
            attach_covers(out, bench, params, settings, free_agents)
        return out, count

    def _pts(v):
        try:
            return round(float(v), 2) if v is not None else None
        except (TypeError, ValueError):
            return None

    def starter_teams(m: dict) -> list[dict]:
        """A team's Sleeper starters with their NFL team (null when unknown), so the page and the
        suggestions can time each one by board.clock.kickoffs (a team on bye is absent there)."""
        rows = []
        for pid in m.get("starters") or []:
            if not pid or pid == "0":
                continue
            sp = sleeper_players.get(pid, {})
            pos = sp.get("position") or ("DEF" if pid.isalpha() else None)
            rows.append({"id": pid, "pos": pos, "team": nflverse_team(sp.get("team") or (pid if pos == "DEF" else None))})
        return rows

    me_m = next((m for m in matchups if m.get("roster_id") == my_rid), None)
    if not mine or not me_m or not me_m.get("matchup_id"):
        return None
    opp_m = next((m for m in matchups if m.get("matchup_id") == me_m["matchup_id"] and m.get("roster_id") != my_rid), None)
    if not opp_m:
        return None
    theirs, count = lineup(opp_m, unprojected)
    if count and len(unprojected) > MAX_UNPROJECTED:
        return None  # too little known about their lineup to quote odds
    league, lost, total = [mine, theirs], [], 0
    ids = [my_rid, opp_m["roster_id"]]
    for m in matchups:
        if m.get("roster_id") not in (my_rid, opp_m["roster_id"]):
            lu, k = lineup(m, lost)
            league.append(lu)
            ids.append(m.get("roster_id"))
            total += k
    use_league = len(league) >= 4 and len(lost) <= 0.1 * max(total, 1) and median_week(settings, board.get("week"))
    # Every regular-season game this week (Sleeper's matchup_id pairs), from the
    # same draws: the prediction ledger freezes them for calibration grading (my side: the suggested lineup).
    # Playoff weeks: none. Sleeper's own playoff matchup_ids hold regular-schedule placeholders until it
    # processes the bracket, so its pairs aren't the games played (review of the wide ledger, Dec 2026).
    games = {}
    for m in matchups if not playoff_week(settings, board.get("week")) else []:
        if m.get("matchup_id") is not None and m.get("roster_id") is not None:
            games.setdefault(m["matchup_id"], []).append(m["roster_id"])
    pairs = [tuple(sorted(v)) for _, v in sorted(games.items(), key=lambda kv: str(kv[0])) if len(v) == 2]
    res = simulate_matchup(mine, theirs, league if use_league else None, n=n, seed=seed, params=params,
                           league_ids=ids if use_league else None, pairs=pairs)
    return {**res, "opponent": (names or {}).get(opp_m["roster_id"], f"Roster {opp_m['roster_id']}"),
            "opponent_roster_id": opp_m["roster_id"], "my_lineup": "suggested",
            # The opponent's starters' NFL teams: when his side has kicked off (week timing audit, J2).
            "opponent_starters": starter_teams(opp_m),
            # My Sleeper starters as set (not the suggested lineup), the empty starter spots on each side and
            # Sleeper's points so far: a settled matchup is a fact from these (suggestions.matchup_state).
            "my_starters": starter_teams(me_m),
            "my_empty": sum(1 for pid in me_m.get("starters") or [] if not pid or pid == "0"),
            "opponent_empty": sum(1 for pid in opp_m.get("starters") or [] if not pid or pid == "0"),
            "my_points": _pts(me_m.get("points")), "their_points": _pts(opp_m.get("points")),
            "unprojected": unprojected, "fitted": params.get("fitted")}
