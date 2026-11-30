"""Kicker inputs from nflverse play-by-play (stdlib): drives that stall in field-goal range,
4th-down choices there, field-goal attempts by distance and each kicker's make/miss by distance.

Research, Dec 2026 (reports/research_k_2026_12.md): own_model's K projection trails the matrix (K
model + Sleeper's projection) by -0.35% pooled 2021-26. A kicker's points are field goals
(3 to 39 yards, 4 for 40-49, 5 for 50+, -1 a miss) plus extra points, so the question is how many
of his team's drives stall in range, how far out, and how often he makes them.

    aggregate(fh)          one pass over a season's play-by-play CSV ->
                           {"g": {"wk|off|def": KF vector}, "k": {gsis: {"wk|team": [[dist, made], ...]}},
                            "x": {gsis: {"wk|team": [xp att, xp made]}}}
    season_agg(cache, s)   cached at .cache/kpbp_{season}.json
    KRates(aggs)           point-in-time windows (games before the week) for a team's offense,
                           a defense, and a kicker's accuracy by distance

Range: a drive "reaches range" when it runs a snap at the opponent's 40 or closer (a 57-yard try
or shorter); "red zone" at the 20. A drive's result is nflverse's fixed_drive_result.
"""
from __future__ import annotations

import csv
import gzip
import json
import math
from collections import defaultdict
from pathlib import Path

from sources import num

KF = ("games", "dr", "r40", "r40_td", "r40_fg", "r20", "r20_td", "r20_fg", "td",
      "fga", "fgm", "fga0", "fga1", "fga2", "fgm0", "fgm1", "fgm2", "dist",
      "xpa", "xpm", "two", "f4_fg", "f4_go", "f4_pu", "f4l_fg", "f4l_go", "f4l_pu")
KI = {k: i for i, k in enumerate(KF)}
RANGE = 40           # yardline_100 at or inside: field-goal range (<= 57-yard try)
LONG_ZONE = (33, 40)  # 4th downs from here are 50-57-yard tries (coach and leg decide)
SCRIMMAGE = ("pass", "run", "field_goal", "punt", "qb_kneel", "qb_spike", "no_play")


def bucket(dist: float) -> int:
    """0: up to 39 yards, 1: 40-49, 2: 50+ (the league's distance tiers)."""
    return 0 if dist < 40 else 1 if dist < 50 else 2


def aggregate(fh) -> dict:
    reader = csv.reader(fh)
    head = next(reader)
    col = {k: i for i, k in enumerate(head)}

    def g(row, k):
        i = col.get(k)
        return row[i] if i is not None and i < len(row) else ""

    out = defaultdict(lambda: [0.0] * len(KF))
    kick = defaultdict(lambda: defaultdict(list))
    xp = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    drives = {}   # (game, off, drive) -> [key, min yardline, result]
    for row in reader:
        if g(row, "season_type") != "REG":
            continue
        off, de, wk = g(row, "posteam"), g(row, "defteam"), g(row, "week")
        if not off or not de:
            continue
        key = f"{wk}|{off}|{de}"
        v = out[key]
        pt = g(row, "play_type")
        dn = g(row, "fixed_drive")
        yl = num(g(row, "yardline_100"), None)
        if dn and pt in SCRIMMAGE:
            d = drives.setdefault((g(row, "game_id"), off, dn), [key, 100.0, g(row, "fixed_drive_result")])
            if yl is not None:
                d[1] = min(d[1], yl)
        if g(row, "down") == "4" and yl is not None and pt in ("pass", "run", "field_goal", "punt"):
            zone = "f4" if yl <= LONG_ZONE[0] else "f4l" if yl <= LONG_ZONE[1] else None
            if zone:
                v[KI[f"{zone}_{'fg' if pt == 'field_goal' else 'pu' if pt == 'punt' else 'go'}"]] += 1
        kid = g(row, "kicker_player_id")
        if g(row, "field_goal_attempt") == "1":
            dist = num(g(row, "kick_distance"), None)
            made = g(row, "field_goal_result") == "made"
            if dist is not None:
                b = bucket(dist)
                v[KI["fga"]] += 1
                v[KI["fgm"]] += made
                v[KI[f"fga{b}"]] += 1
                v[KI[f"fgm{b}"]] += made
                v[KI["dist"]] += dist
                if kid:
                    kick[kid][f"{wk}|{off}"].append([int(dist), int(made)])
        if g(row, "extra_point_attempt") == "1":
            made = g(row, "extra_point_result") == "good"
            v[KI["xpa"]] += 1
            v[KI["xpm"]] += made
            if kid:
                x = xp[kid][f"{wk}|{off}"]
                x[0] += 1
                x[1] += made
        if g(row, "two_point_attempt") == "1":
            v[KI["two"]] += 1
    for key, low, res in drives.values():
        v = out[key]
        v[KI["dr"]] += 1
        td = res == "Touchdown"
        fg = res in ("Field goal", "Missed field goal")
        v[KI["td"]] += td
        if low <= RANGE:
            v[KI["r40"]] += 1
            v[KI["r40_td"]] += td
            v[KI["r40_fg"]] += fg
        if low <= 20:
            v[KI["r20"]] += 1
            v[KI["r20_td"]] += td
            v[KI["r20_fg"]] += fg
    for v in out.values():
        v[KI["games"]] = 1.0
    return {"g": dict(out), "k": {k: dict(v) for k, v in kick.items()}, "x": {k: dict(v) for k, v in xp.items()}}


def season_agg(cache_dir: Path, season: int, pbp_path: Path | None = None, refresh: bool = False) -> dict | None:
    cache = Path(cache_dir) / f"kpbp_{season}.json"
    if cache.exists() and not refresh:
        return json.loads(cache.read_text())
    if pbp_path is None or not Path(pbp_path).exists():
        return None
    opener = gzip.open if str(pbp_path).endswith(".gz") else open
    with opener(pbp_path, "rt", newline="") as fh:
        agg = aggregate(fh)
    cache.write_text(json.dumps(agg, separators=(",", ":")))
    return agg


def load(cache_dir: Path, seasons, pbp_dir: Path | None = None) -> "KRates":
    aggs = {}
    for s in seasons:
        p = None if pbp_dir is None else Path(pbp_dir) / f"play_by_play_{s}.csv.gz"
        a = season_agg(cache_dir, s, p)
        if a is not None:
            aggs[s] = a
    return KRates(aggs)


# ---------------------------------------------------------------------------
# Point-in-time rates
# ---------------------------------------------------------------------------
# league make rate by distance: logistic in distance, fitted on the league's attempts before the week
def _logit_fit(att: list[tuple[float, int, float]], iters: int = 25) -> tuple[float, float]:
    """Weighted logistic regression made ~ a + b (dist - 40) by Newton steps."""
    a, b = 2.0, -0.1
    for _ in range(iters):
        ga = gb = haa = hab = hbb = 0.0
        for d, m, w in att:
            x = d - 40.0
            p = 1.0 / (1.0 + math.exp(-(a + b * x)))
            r = m - p
            ga += w * r; gb += w * r * x
            q = w * p * (1 - p)
            haa += q; hab += q * x; hbb += q * x * x
        det = haa * hbb - hab * hab
        if det <= 1e-12:
            break
        da = (hbb * ga - hab * gb) / det
        db = (haa * gb - hab * ga) / det
        a += da; b += db
        if abs(da) < 1e-7 and abs(db) < 1e-9:
            break
    return a, b


def p_make(a: float, b: float, dist: float, skill: float = 0.0) -> float:
    return 1.0 / (1.0 + math.exp(-(a + b * (dist - 40.0) + skill)))


class KRates:
    """aggs: {season: aggregate()}. Every window holds only games before (season, week)."""

    SEASON_W = (1.0, 0.5)   # this season's games, last season's

    def __init__(self, aggs: dict):
        self.off = defaultdict(list)    # team -> [(s, w, vec)]
        self.dfn = defaultdict(list)
        self.kick = defaultdict(list)   # gsis -> [(s, w, team, [[dist, made]...], xpa, xpm)]
        self.league = defaultdict(lambda: [0.0] * len(KF))   # (s, w) -> sum over that week's team-games
        for s, agg in aggs.items():
            s = int(s)
            for key, v in agg["g"].items():
                wk, off, de = key.split("|")
                self.off[off].append((s, int(wk), v))
                self.dfn[de].append((s, int(wk), v))
                lg = self.league[(s, int(wk))]
                for i, x in enumerate(v):
                    lg[i] += x
            xs = agg.get("x", {})
            seen = set()
            for kid, by in agg.get("k", {}).items():
                for kk, fgs in by.items():
                    wk, team = kk.split("|")
                    xa, xm = xs.get(kid, {}).get(kk, [0, 0])
                    self.kick[kid].append((s, int(wk), team, fgs, xa, xm))
                    seen.add((kid, kk))
            for kid, by in xs.items():
                for kk, (xa, xm) in by.items():
                    if (kid, kk) not in seen:
                        wk, team = kk.split("|")
                        self.kick[kid].append((s, int(wk), team, [], xa, xm))
        for d in (self.off, self.dfn, self.kick):
            for v in d.values():
                v.sort(key=lambda t: (t[0], t[1]))
        self._lg_memo = {}
        self._curve_memo = {}

    # -- league ---------------------------------------------------------------
    def league_vec(self, s: int, w: int) -> list[float]:
        """Sum over last season and this season's weeks before w (per team-game rates divide by games)."""
        key = (s, w)
        if key not in self._lg_memo:
            tot = [0.0] * len(KF)
            for (ys, yw), v in self.league.items():
                if ys == s - 1 or (ys == s and yw < w):
                    for i, x in enumerate(v):
                        tot[i] += x
            self._lg_memo[key] = tot
        return self._lg_memo[key]

    def curve(self, s: int) -> tuple[float, float]:
        """League make probability by distance from the three seasons before s (stable within a season)."""
        if s not in self._curve_memo:
            att = []
            for kid, games in self.kick.items():
                for ys, yw, team, fgs, _, _ in games:
                    if s - 3 <= ys < s:
                        att.extend((d, m, 1.0) for d, m in fgs)
            self._curve_memo[s] = _logit_fit(att) if len(att) > 200 else (2.4, -0.11)
        return self._curve_memo[s]

    # -- windows ----------------------------------------------------------------
    def _window(self, games, s, w, n):
        xs = [g for g in games if (g[0] == s and g[1] < w) or g[0] == s - 1]
        cur = [g for g in xs if g[0] == s][::-1][:n]
        prev = [g for g in xs if g[0] == s - 1][::-1][:max(0, n - len(cur))]
        return [(g, self.SEASON_W[0]) for g in cur] + [(g, self.SEASON_W[1]) for g in prev]

    def _sum(self, games, s, w, n):
        tot = [0.0] * len(KF)
        for (_, _, v), wt in self._window(games, s, w, n):
            for i, x in enumerate(v):
                tot[i] += wt * x
        return tot

    def team(self, team: str, s: int, w: int, n: int = 16, k: float = 4.0, side: str = "off") -> dict:
        """Rates for a team's offense (side 'off') or what a defense allowed ('def'), shrunk toward the
        league with k games of league evidence. Values are rates (not log ratios)."""
        v = self._sum((self.off if side == "off" else self.dfn).get(team, []), s, w, n)
        lg = self.league_vec(s, w)
        g, lgg = v[KI["games"]], max(lg[KI["games"]], 1.0)

        def per_game(f):
            return (v[KI[f]] + k * lg[KI[f]] / lgg) / (g + k)

        def rate(nm, dn, kk=None):
            kk = k if kk is None else kk
            lr = lg[KI[nm]] / max(lg[KI[dn]], 1.0)
            dpg = lg[KI[dn]] / lgg
            return (v[KI[nm]] + kk * dpg * lr) / (v[KI[dn]] + kk * dpg)

        f4 = ("f4_fg", "f4_go", "f4_pu")
        f4l = ("f4l_fg", "f4l_go", "f4l_pu")

        def share(nm, group):
            num_ = v[KI[nm]]
            den = sum(v[KI[x]] for x in group)
            lnum = lg[KI[nm]]
            lden = max(sum(lg[KI[x]] for x in group), 1.0)
            kk = k * lden / lgg
            return (num_ + kk * lnum / lden) / (den + kk)

        return {"games": g, "dr_g": per_game("dr"), "r40_g": per_game("r40"), "r20_g": per_game("r20"),
                "r40_fg": rate("r40_fg", "r40"), "r40_td": rate("r40_td", "r40"),
                "r20_fg": rate("r20_fg", "r20"), "r20_td": rate("r20_td", "r20"),
                "fga_g": per_game("fga"), "xpa_g": per_game("xpa"), "td_g": per_game("td"),
                "sh2": share("fga2", ("fga0", "fga1", "fga2")), "sh1": share("fga1", ("fga0", "fga1", "fga2")),
                "f4_go": share("f4_go", f4), "f4l_go": share("f4l_go", f4l), "f4l_fg": share("f4l_fg", f4l),
                "dist": rate("dist", "fga"), "two_r": rate("two", "td")}

    def kicker(self, gsis: str, s: int, w: int, n_seasons: int = 3, k_att: float = 20.0, decay: float = 0.7) -> dict:
        """His make skill over the league's curve (log-odds, shrunk by k_att attempts), his share of 50+
        tries and long attempts, his XP rate, and games he kicked (any team), seasons s-n..s before w."""
        a, b = self.curve(s)
        res = att = 0.0
        long_ = n_fg = 0.0
        xa = xm = 0.0
        games = 0
        for ys, yw, team, fgs, xpa, xpm in self.kick.get(gsis, []):
            if not ((ys == s and yw < w) or (s - n_seasons <= ys < s)):
                continue
            wt = decay ** (s - ys)
            games += 1
            for d, m in fgs:
                p = p_make(a, b, d)
                res += wt * (m - p)
                att += wt * p * (1 - p)   # information in the logit scale
                n_fg += wt
                long_ += wt * (d >= 50)
            xa += wt * xpa
            xm += wt * xpm
        skill = res / (att + k_att * 0.15) if att or k_att else 0.0
        return {"skill": skill, "n_fg": n_fg, "sh50": (long_ + 2.0 * 0.15) / (n_fg + 2.0),
                "xp": (xm + 10 * 0.95) / (xa + 10), "games": games}
