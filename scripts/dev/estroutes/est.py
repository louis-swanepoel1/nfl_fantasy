"""Estimated routes per game without the season's own participation (BACKLOG I1; research only).

nflverse has not published 2026 participation, so a row of season S is built only from what a
live build has for S (snap counts, play-by-play) plus participation of seasons < S. 2021-25 rows
are built exactly the same way, which is what lets them be checked against the real routes.

"Routes" follow scripts/route_share.py: plays he is on the field for with qb_dropback = 1.

Two pre-registered candidates (reports/registry/est_routes.jsonl, idea est_routes):
  E0_trait_x_snaps   routes = trait_i x snaps x (team dropbacks / team offensive plays)
                     trait_i = (his earlier routes + k x prior) / (his earlier pass snaps + k),
                     prior = position x depth role (snap rank at his position in the game)
                     routes per pass snap on the seasons before; k by nested walk-forward.
  E1_game_adjusted   a per-position least-squares fit, on earlier seasons only, of real routes on
                     E0, pass snaps, targets, carries, pass rate and score margin; targets floor.
Route share = routes / team dropbacks, clipped to [0, 1].

Standard library only (the fit is an 8-column normal-equation solve).

    python scripts/dev/estroutes/est.py agg      # per-season aggregates -> .cache/estroutes/
    python scripts/dev/estroutes/est.py pack     # the frozen pick -> .cache/est_routes.json.gz
"""
from __future__ import annotations

import csv
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
CACHE = ROOT / ".cache"
AGG_DIR = CACHE / "estroutes"
PACKED = CACHE / "est_routes.json.gz"
PICK = ROOT / "reports" / "registry" / "est_routes_pick.json"

POSITIONS = ("WR", "TE", "RB")
POS_LABEL = {"WR": "WR", "TE": "TE", "RB": "RB", "HB": "RB"}      # snap-count labels kept
K_GRID = (0.0, 5.0, 10.0, 20.0, 40.0, 80.0, 160.0, 320.0, 640.0, 1280.0, 2560.0)   # shrinkage, in pass snaps
K_DEFAULT = 40.0             # only when no earlier season can choose (never on a scored season)
PRIOR_DEFAULT = {"WR": 0.95, "TE": 0.75, "RB": 0.70}               # no earlier season at all
FIRST_SNAPS = 2019           # snap counts start here
FIRST_INNER = 2020           # first season with a season before it
TEAM_FIX = {"LAR": "LA", "OAK": "LV", "SD": "LAC", "STL": "LA"}
E1_COLS = ("one", "e0", "pass_snaps", "targets", "carries", "ps_x_passrate", "ps_x_margin", "snaps")
# game row: [gsis, week, team, pos, snaps, team plays, team dropbacks, targets, carries, margin, role]
G, W, T, P, SN, PL, DB, TG, CA, MG, RO = range(11)


def _on(v) -> bool:
    return v in ("1", "1.0")


def _team(t: str) -> str:
    return TEAM_FIX.get(t, t)


def pfr_to_gsis() -> dict:
    """PFR id -> gsis id: DynastyProcess's map (the one sources.Fetcher.pfr_map reads), then draft picks."""
    out = {}
    for name, a, b in (("draft_picks.csv", "pfr_player_id", "gsis_id"), ("db_playerids.csv", "pfr_id", "gsis_id")):
        p = CACHE / name
        if p.exists():
            with p.open(newline="") as fh:
                for r in csv.DictReader(fh):
                    if r.get(a) not in (None, "", "NA") and r.get(b) not in (None, "", "NA"):
                        out[r[a]] = r[b]
    return out


def build_agg(season: int, ids: dict | None = None) -> dict:
    """One season's live-available game rows (+ the real routes where participation exists)."""
    ids = ids if ids is not None else pfr_to_gsis()
    pbp = CACHE / f"play_by_play_{season}.csv.gz"
    db, tg, car, mg = {}, {}, {}, {}
    with gzip.open(pbp, "rt", newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("season_type", "REG") != "REG" or not r.get("posteam"):
                continue
            wk, team = int(r["week"]), _team(r["posteam"])
            if (team, wk) not in mg:
                try:
                    d = float(r["home_score"]) - float(r["away_score"])
                    mg[(team, wk)] = d if _team(r["home_team"]) == team else -d
                except (KeyError, ValueError):
                    mg[(team, wk)] = 0.0
            if _on(r.get("two_point_attempt")):
                continue
            if _on(r.get("qb_dropback")) and not _on(r.get("aborted_play")):
                db[(team, wk)] = db.get((team, wk), 0) + 1
            if _on(r.get("pass_attempt")) and r.get("receiver_player_id"):
                k = (r["receiver_player_id"], wk)
                tg[k] = tg.get(k, 0) + 1
            if _on(r.get("rush_attempt")) and r.get("rusher_player_id"):
                k = (r["rusher_player_id"], wk)
                car[k] = car.get(k, 0) + 1
    rows, plays, seen, unmapped = [], {}, 0, 0
    with (CACHE / f"snap_counts_{season}.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r["game_type"] != "REG":
                continue
            wk, team, n = int(r["week"]), _team(r["team"]), int(float(r["offense_snaps"] or 0))
            plays[(team, wk)] = max(plays.get((team, wk), 0), n)
            pos = POS_LABEL.get(r["position"])
            if pos and n > 0:
                seen += 1
                g = ids.get(r["pfr_player_id"])
                if not g:
                    unmapped += 1
                    continue
                rows.append([g, wk, team, pos, n])
    out = add_roles([[g, wk, team, pos, n, plays[(team, wk)], db.get((team, wk), 0), tg.get((g, wk), 0),
                      car.get((g, wk), 0), mg.get((team, wk), 0.0), 0] for g, wk, team, pos, n in rows])
    truth = None
    part = CACHE / f"pbp_participation_{season}.csv"
    if part.exists():
        import route_share as RS
        truth = {g: {str(w): [_team(v[0]), v[1], v[2]] for w, v in wks.items()}
                 for g, wks in RS.season_games(part, pbp).items()}
    return {"season": season, "games": out, "truth": truth, "snap_rows": seen, "unmapped": unmapped}


def add_roles(rows: list) -> list:
    """Depth role = his snap rank at his position on his team in that game (1, 2, 3, 4 = fourth or lower)."""
    by = {}
    for r in rows:
        by.setdefault((r[T], r[W], r[P]), []).append(r)
    for grp in by.values():
        grp.sort(key=lambda r: (-r[SN], r[G]))
        for i, r in enumerate(grp):
            r[RO] = min(i + 1, 4)
    return rows


def agg(season: int, refresh: bool = False) -> dict:
    p = AGG_DIR / f"agg_{season}.json.gz"
    if p.exists() and not refresh:
        return json.loads(gzip.decompress(p.read_bytes()))
    a = build_agg(season)
    AGG_DIR.mkdir(parents=True, exist_ok=True)
    p.write_bytes(gzip.compress(json.dumps(a, separators=(",", ":")).encode(), 6))
    return a


def load_aggs(seasons=range(FIRST_SNAPS, 2027)) -> dict:
    return {s: agg(s) for s in seasons if (CACHE / f"snap_counts_{s}.csv").exists()}


# ---------------------------------------------------------------- the estimator (pure, stdlib)

def pass_snaps(r) -> float:
    """His snaps x the team's dropback rate in the game: the pass snaps we expect he played."""
    return r[SN] * r[DB] / r[PL] if r[PL] else 0.0


def real_routes(a: dict, r):
    """(routes, team dropbacks) from the season's participation; None when the team game has none."""
    t = (a.get("truth") or {}).get(r[G], {}).get(str(r[W]))
    if t and t[0] == r[T]:
        return t[1], t[2]
    d = team_dropbacks(a).get((r[T], r[W]))
    return (0, d) if d else None


def team_dropbacks(a: dict) -> dict:
    if "_tdb" not in a:
        a["_tdb"] = {(v[0], int(w)): v[2] for wks in (a.get("truth") or {}).values() for w, v in wks.items()}
    return a["_tdb"]


class History:
    """Everything learned from participation of seasons strictly before `season`."""

    def __init__(self, aggs: dict, season: int):
        self.season = season
        self.routes, self.ps, role_r, role_p = {}, {}, {}, {}
        self.used = sorted(s for s, a in aggs.items() if s < season and a.get("truth"))
        for s in self.used:
            a = aggs[s]
            for r in a["games"]:
                t = real_routes(a, r)
                if t is None:
                    continue
                p = pass_snaps(r)
                self.routes[r[G]] = self.routes.get(r[G], 0.0) + t[0]
                self.ps[r[G]] = self.ps.get(r[G], 0.0) + p
                for key in ((r[P], r[RO]), (r[P], 0)):
                    role_r[key] = role_r.get(key, 0.0) + t[0]
                    role_p[key] = role_p.get(key, 0.0) + p
        self.role = {k: role_r[k] / role_p[k] for k in role_r if role_p[k] > 0}

    def prior(self, pos: str, role: int) -> float:
        return self.role.get((pos, role), self.role.get((pos, 0), PRIOR_DEFAULT[pos]))

    def known(self, gsis: str) -> bool:
        return self.ps.get(gsis, 0.0) > 0

    def trait(self, gsis: str, pos: str, role: int, k: float) -> float:
        p, pr = self.ps.get(gsis, 0.0), self.prior(pos, role)
        return (self.routes.get(gsis, 0.0) + k * pr) / (p + k) if p + k > 0 else pr


def e0_routes(h: History, r, k: float) -> float:
    return max(0.0, h.trait(r[G], r[P], r[RO], k) * pass_snaps(r))


def share(routes: float, dropbacks: float) -> float:
    return min(1.0, max(0.0, routes / dropbacks)) if dropbacks else 0.0


def choose_k(aggs: dict, season: int, hists: dict | None = None) -> dict:
    """Per position, the k with the lowest route-share MAE on the seasons before `season`, each
    of them estimated from the seasons before it (nested walk-forward; `season` itself unread)."""
    err = {pos: dict.fromkeys(K_GRID, 0.0) for pos in POSITIONS}
    n = dict.fromkeys(POSITIONS, 0)
    for t in range(FIRST_INNER, season):
        a = aggs.get(t)
        if not a or not a.get("truth"):
            continue
        h = (hists or {}).get(t) or History(aggs, t)
        for r in a["games"]:
            tr = real_routes(a, r)
            if tr is None or not r[DB]:
                continue
            y, n[r[P]] = share(tr[0], tr[1]), n[r[P]] + 1
            for k in K_GRID:
                err[r[P]][k] += abs(share(e0_routes(h, r, k), r[DB]) - y)
    return {pos: (min(K_GRID, key=lambda k: (err[pos][k], k)) if n[pos] else K_DEFAULT) for pos in POSITIONS}


def e1_x(r, e0: float) -> list:
    ps = pass_snaps(r)
    pr = r[DB] / r[PL] if r[PL] else 0.0
    return [1.0, e0, ps, float(r[TG]), float(r[CA]), ps * (pr - 0.6), ps * r[MG] / 10.0, float(r[SN])]


def solve(xtx: list, xty: list, ridge: float = 1e-6) -> list:
    n = len(xty)
    m = [list(xtx[i]) + [xty[i]] for i in range(n)]
    for i in range(n):
        m[i][i] += ridge
    for c in range(n):
        piv = max(range(c, n), key=lambda i: abs(m[i][c]))
        m[c], m[piv] = m[piv], m[c]
        if abs(m[c][c]) < 1e-12:
            continue
        for i in range(n):
            if i != c:
                f = m[i][c] / m[c][c]
                if f:
                    m[i] = [a - f * b for a, b in zip(m[i], m[c])]
    return [m[i][n] / m[i][i] if abs(m[i][i]) > 1e-12 else 0.0 for i in range(n)]


def fit_e1(aggs: dict, season: int, k: dict, hists: dict | None = None) -> dict:
    """Per-position coefficients from seasons < `season`, each training row's E0 built from the
    seasons before its own. None for a position with no training rows (E1 then equals E0)."""
    n = len(E1_COLS)
    acc = {pos: ([[0.0] * n for _ in range(n)], [0.0] * n, 0) for pos in POSITIONS}
    for t in range(FIRST_INNER, season):
        a = aggs.get(t)
        if not a or not a.get("truth"):
            continue
        h = (hists or {}).get(t) or History(aggs, t)
        for r in a["games"]:
            tr = real_routes(a, r)
            if tr is None or not r[DB]:
                continue
            x = e1_x(r, e0_routes(h, r, k[r[P]]))
            xtx, xty, c = acc[r[P]]
            for i in range(n):
                xi = x[i]
                xty[i] += xi * tr[0]
                row = xtx[i]
                for j in range(n):
                    row[j] += xi * x[j]
            acc[r[P]] = (xtx, xty, c + 1)
    return {pos: (solve(xtx, xty) if c >= 200 else None) for pos, (xtx, xty, c) in acc.items()}


def e1_routes(r, e0: float, coef) -> float:
    if not coef:
        return e0
    y = sum(c * x for c, x in zip(coef, e1_x(r, e0)))
    return max(float(r[TG]), min(max(0.0, y), float(r[SN]), float(r[DB])))


class Estimator:
    """The estimator for rows of one season: history, k and the E1 fit all from seasons before it."""

    def __init__(self, aggs: dict, season: int, hists: dict | None = None):
        self.season = season
        self.h = (hists or {}).get(season) or History(aggs, season)
        self.k = choose_k(aggs, season, hists)
        self.coef = fit_e1(aggs, season, self.k, hists)

    def routes(self, r, which: str = "E0") -> float:
        e0 = e0_routes(self.h, r, self.k[r[P]])
        return e0 if which == "E0" else e1_routes(r, e0, self.coef.get(r[P]))

    def share(self, r, which: str = "E0") -> float:
        return share(self.routes(r, which), r[DB])


def pick() -> str:
    return json.loads(PICK.read_text())["pick"]


def pack(seasons=range(2020, 2027), which: str | None = None, dest: Path = PACKED) -> dict:
    """{season: {gsis: {week: [team, estimated routes, team dropbacks]}}}: route_share.pack's shape,
    routes a float. 2020 (estimated from 2019 alone) is there for the last-season games the jump reads."""
    which = which or pick().split("_")[0]
    aggs = load_aggs()
    hists = {s: History(aggs, s) for s in aggs}
    out = {}
    for s in seasons:
        if s not in aggs:
            continue
        e = Estimator(aggs, s, hists)
        by = {}
        for r in aggs[s]["games"]:
            if r[DB]:
                by.setdefault(r[G], {})[str(r[W])] = [r[T], round(min(e.routes(r, which), r[DB]), 2), r[DB]]
        out[str(s)] = by
    dest.write_bytes(gzip.compress(json.dumps(out, separators=(",", ":")).encode(), 9))
    return out


def load(path: Path = PACKED) -> dict | None:
    """The packed estimates, as route_share.load() returns the real ones (RouteShare(load()) works)."""
    return json.loads(gzip.decompress(Path(path).read_bytes())) if Path(path).exists() else None


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "agg":
        ids = pfr_to_gsis()
        for s in range(FIRST_SNAPS, 2027):
            a = build_agg(s, ids)
            AGG_DIR.mkdir(parents=True, exist_ok=True)
            (AGG_DIR / f"agg_{s}.json.gz").write_bytes(gzip.compress(json.dumps(a, separators=(",", ":")).encode(), 6))
            print(s, "rows", len(a["games"]), "of", a["snap_rows"], "unmapped", a["unmapped"],
                  "truth players", len(a["truth"] or {}), flush=True)
    elif cmd == "pack":
        p = pack()
        print({s: len(v) for s, v in p.items()}, f"wrote {PACKED} ({PACKED.stat().st_size / 1e6:.2f} MB)")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
