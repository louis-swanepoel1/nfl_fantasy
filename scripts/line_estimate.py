"""The later-week line estimate: lines.py's nested pick, for weeks after next with no posted line (standard library).

Behind `data/line_estimate_switch.json`, one boolean per reader, all OFF until the owner's word; evidence
reports/line_estimate_live.md (idea line_estimate_live, reports/registry/line_estimate_live.jsonl). Off, or a
switch file missing or unreadable, every reader gets exactly `model.Data.lines`.

What it estimates (scripts/dev/futurenext/lines.py, test B; the frame scripts/dev/lineest/): two ridge ratings, one
on points scored ("pts") and one on the posted lines' implied points ("mkt"), each

    implied = mu + s**h * (off[team] - def[opp]) +/- edge        (h = weeks ahead of the build week)

with mu and the home edge from last season's games plus this season's before the build week, off/def solved on
this season's games before the build week with a ridge pull (lam) toward carry x last season's final rating. The
candidate (E0 = today's, R_pts, R_mkt or R_mix = the average of the two) and each rating's (lam, carry, s) are the
ones picked on line error in the seasons before this one only, read from `data/line_estimate_params.json` (exported
once a season by scripts/dev/lineest/export.py, with last season's final ratings and game sums, so the build needs
nothing but this season's games and posted lines, which model.Data already holds).

One method: every reader (kdef K and DEF later weeks, model.TeamModel team volume) calls `lines`. This week and next
week never change, nor does a week with a posted line. Any doubt (switch off, params missing or for another season,
a solve that fails, a team with under 2 games this season) gives today's estimate, with a plain page warning when
the switch is on.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SWITCH = ROOT / "data" / "line_estimate_switch.json"
PARAMS = ROOT / "data" / "line_estimate_params.json"
READERS = ("K", "DEF", "volume")
MIN_GAMES = 2            # today's estimate also needs 2 games a side (model.Data._ppg)
_ATTR = "_line_estimate_state"


def load_switch(path: Path | None = None) -> dict:
    """{reader: bool}; only a literal true switches a reader on; missing or unreadable = all off."""
    try:
        doc = json.loads(Path(path or SWITCH).read_text())
        sw = doc.get("readers") or {}
    except (OSError, ValueError, AttributeError):
        sw = {}
    if not isinstance(sw, dict):
        sw = {}
    return {r: sw.get(r) is True for r in READERS}


def load_params(path: Path | None = None) -> dict | None:
    try:
        return json.loads(Path(path or PARAMS).read_text())
    except (OSError, ValueError):
        return None


# ------------------------------------------------------------------------------------------------ the ratings
def solve(A: list[list[float]], b: list[float]) -> list[float]:
    """x with A x = b (Gaussian elimination, partial pivoting). Raises ValueError on a singular matrix."""
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        if abs(M[p][c]) < 1e-12:
            raise ValueError("singular ridge system")
        M[c], M[p] = M[p], M[c]
        piv = M[c][c]
        for r in range(c + 1, n):
            f = M[r][c] / piv
            if f:
                Mr, Mc = M[r], M[c]
                for k in range(c, n + 1):
                    Mr[k] -= f * Mc[k]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (M[r][n] - sum(M[r][k] * x[k] for k in range(r + 1, n))) / M[r][r]
    return x


def observations(games: list[dict], kind: str) -> list[tuple]:
    """[(team, opp, e, y)] two per game: points scored (pts) or the posted line's implied points (mkt)."""
    out = []
    for g in games:
        if kind == "pts":
            a, b = g.get("hs"), g.get("as")
        else:
            a = b = None
            if g.get("spread") is not None and g.get("total") is not None:
                a, b = g["total"] / 2 + g["spread"] / 2, g["total"] / 2 - g["spread"] / 2
        if a is None or b is None:
            continue
        out.append((g["home"], g["away"], 1.0, a))
        out.append((g["away"], g["home"], -1.0, b))
    return out


def rating(cur_games: list[dict], kind: str, setting: dict, prior: dict, base: list) -> tuple:
    """(mu, edge, off, dfn) as lines.rating makes it: off/dfn {team: rating}. `base` = last season's
    [home sum, home n, away sum, away n] of y; `prior` = last season's final {team: [off, dfn]}."""
    lam, carry = float(setting["lam"]), float(setting["carry"])
    cur = observations(cur_games, kind)
    hs, hn, as_, an = base
    hs += sum(y for _t, _o, e, y in cur if e > 0)
    hn += sum(1 for _t, _o, e, _y in cur if e > 0)
    as_ += sum(y for _t, _o, e, y in cur if e < 0)
    an += sum(1 for _t, _o, e, _y in cur if e < 0)
    mu = (hs + as_) / (hn + an)
    edge = (hs / hn - as_ / an) / 2
    teams = sorted({t for t, _o, _e, _y in cur} | {o for _t, o, _e, _y in cur} | set(prior))
    T = {t: i for i, t in enumerate(teams)}
    n = len(teams)
    A = [[0.0] * (2 * n) for _ in range(2 * n)]
    b = [0.0] * (2 * n)
    for t, o, e, y in cur:
        i, j = T[t], n + T[o]
        r = y - mu - e * edge
        A[i][i] += 1
        A[j][j] += 1
        A[i][j] -= 1
        A[j][i] -= 1
        b[i] += r
        b[j] -= r
    for t, k in T.items():
        po, pd = prior.get(t, (0.0, 0.0))
        A[k][k] += lam
        A[n + k][n + k] += lam
        b[k] += lam * carry * po
        b[n + k] += lam * carry * pd
    th = solve(A, b)
    return mu, edge, {t: th[k] for t, k in T.items()}, {t: th[n + k] for t, k in T.items()}


class Estimate:
    """The nested pick's line for every game of a season after the build week, from the games before it.
    games: [{week, home, away, hs, as, spread, total}] of this season (lines.py's shape)."""

    def __init__(self, games: list[dict], build_week: int, params: dict):
        self.week = build_week
        self.kind = params["picked"]
        before = [g for g in games if g["week"] < build_week]
        played = {}
        for g in before:
            if g.get("hs") is not None and g.get("as") is not None:
                for t in (g["home"], g["away"]):
                    played[t] = played.get(t, 0) + 1
        self.played = played
        self.ratings = {}
        for k in {"R_pts": ("pts",), "R_mkt": ("mkt",), "R_mix": ("pts", "mkt")}.get(self.kind, ()):
            r = params["ratings"]["R_" + k]
            prior = {t: tuple(v) for t, v in (r.get("prior") or {}).items()}
            self.ratings[k] = (rating(before, k, r, prior, list(r["base"])), float(r["shrink"]))
        self.games = {(g["home"], g["away"], g["week"]) for g in games}

    def implied(self, home: str, away: str, week: int) -> tuple[float, float] | None:
        """(home implied, away implied) or None (E0 picked, or a side with under MIN_GAMES games)."""
        if not self.ratings or min(self.played.get(home, 0), self.played.get(away, 0)) < MIN_GAMES:
            return None
        h = week - self.week
        hi = ai = 0.0
        for (mu, edge, off, dfn), s in self.ratings.values():
            f = s ** h
            hi += mu + f * (off.get(home, 0.0) - dfn.get(away, 0.0)) + edge
            ai += mu + f * (off.get(away, 0.0) - dfn.get(home, 0.0)) - edge
        k = len(self.ratings)
        return hi / k, ai / k

    def line(self, home: str, away: str, week: int) -> tuple[float, float] | None:
        """(home spread, total) rounded as lines.py's feed and Data.lines round them."""
        v = self.implied(home, away, week)
        if v is None:
            return None
        hi, ai = v
        return round(hi - ai, 1), round(hi + ai, 1)


# ------------------------------------------------------------------------------------------------ the live hook
def season_games(d) -> list[dict]:
    """lines.py's game rows from model.Data: scores before the build week (Data.score), posted lines (Data.games)."""
    out = []
    for (team, wk), g in d.games.items():
        if not g.get("home"):
            continue
        sc = d.score.get((team, wk))
        out.append({"week": wk, "home": team, "away": g["opp"], "hs": sc[0] if sc else None,
                    "as": sc[1] if sc else None,
                    "spread": g["spread"], "total": g["total"]})
    return out


def _warnings_of(ctx) -> list | None:
    w = getattr(getattr(ctx, "inp", None), "warnings", None)
    return w if isinstance(w, list) else None


def _state(d) -> dict:
    st = getattr(d, _ATTR, None)
    if st is None:
        st = {"switch": load_switch(), "est": None, "built": False, "warn": []}
        setattr(d, _ATTR, st)
    return st


def _build(d, st: dict) -> None:
    st["built"] = True
    params = load_params()
    if params is None:
        st["warn"].append("Later-week lines use today's estimate: the line estimate's parameters are missing.")
        return
    if int(params.get("season", 0)) != int(d.season):
        st["warn"].append(f"Later-week lines use today's estimate: the line estimate's parameters are for "
                          f"{params.get('season')}, not {d.season}.")
        return
    try:
        st["est"] = Estimate(season_games(d), d.week, params)
    except (KeyError, ValueError, TypeError, ZeroDivisionError) as e:
        st["warn"].append(f"Later-week lines use today's estimate: the line estimate failed ({type(e).__name__}).")
        return
    if st["est"].ratings:
        thin = sorted({t for (t, _w), g in d.games.items() if _w > d.week + 1}
                      - {t for t, n in st["est"].played.items() if n >= MIN_GAMES})
        if thin:
            st["warn"].append(f"Later-week lines use today's estimate for {', '.join(thin[:4])}"
                              f"{' and more' if len(thin) > 4 else ''}: under {MIN_GAMES} games this season.")


def lines(d, team: str, week: int, reader: str, ctx=None) -> tuple:
    """(team spread, total, is_proxy) for `reader`: model.Data.lines, or the nested pick when the reader's switch
    is on and the week is after next with no posted line. ctx: anything with .inp.warnings (the page warnings)."""
    base = d.lines(team, week)
    if not base[2] or week <= d.week + 1:
        return base
    st = _state(d)
    if not st["switch"].get(reader):
        return base
    if not st["built"]:
        _build(d, st)
    warn = _warnings_of(ctx)
    if warn is not None:
        warn.extend(w for w in st["warn"] if w not in warn)
    est = st["est"]
    g = d.games.get((team, week))
    if est is None or g is None:
        return base
    home, away = (team, g["opp"]) if g["home"] else (g["opp"], team)
    v = est.line(home, away, week)
    if v is None:
        return base
    sp, tot = v
    return (sp if g["home"] else -sp), tot, True
