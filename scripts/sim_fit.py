"""Offline fitting and calibration for the matchup simulator (scripts/sim.py).

    python scripts/sim_fit.py proj         # pre-kickoff projections for every row (cached in --work)
    python scripts/sim_fit.py corr         # pairwise correlations, with sample sizes and stability
    python scripts/sim_fit.py tune         # choose the spread on 2025 (player coverage + league Brier)
    python scripts/sim_fit.py confirm      # untouched check on 2026 weeks 2-10
    python scripts/sim_fit.py params       # write data/sim_params.json for the live board
    python scripts/sim_fit.py all          # everything above, then reports/sim_calibration.md

Point-in-time throughout: the projection of a row is a number known before his
kickoff (pregame_projections: the ledger's frozen pregame mean, else our own
model's walk-forward mean, else his points a game before the week), a player on a
reserve list that week is ruled out (reserve_status), and every distribution or
correlation used to judge week w of season s is fitted on seasons before s plus
s's weeks before w, weighted by the data policy.

The leak this replaces (23 Dec 2026, reports/sim_params_refit.md): the projection
used to be matrix.Models.predict (board_projections, .cache/sim_proj.json), which
reads the row's `sleeper`, Sleeper's projection as stored AFTER the game (about 0
for a man who sat). attach() now refuses any projection without a pre-kickoff
source tag, and write_params refuses rows that didn't come through it.

Selection protocol (CLAUDE.md): the spread and the correlation scale are chosen
on 2025 only; 2026 weeks 2-10 are scored once with those choices, untouched.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import statistics
import sys
import time
import urllib.request
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import sim  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache"
PACKED = ROOT / "data" / "training"
REPORT = ROOT / "reports" / "sim_calibration.md"
RESULTS = CACHE / "sim_results.json"
CONFIRM_SEASON, SELECT_SEASON = 2026, 2025
CONFIRM_WEEKS = list(range(2, 11))
SELECT_WEEKS = list(range(2, 15))  # 2025 regular season before the fantasy playoffs
LEAGUES = {2023: "989901107994345472", 2024: "1049438427567071232", 2025: "1180793812712361984"}


# ---------------------------------------------------------------------------
# Rows and point-in-time board projections
# ---------------------------------------------------------------------------
def load_rows(last_week: int | None = None) -> list[dict]:
    rows = []
    for y in range(2020, CONFIRM_SEASON):
        rows.extend(json.loads(gzip.decompress((PACKED / f"rows_{y}.json.gz").read_bytes())))
    w = 2
    while True:
        p = CACHE / f"matrix_rows_{CONFIRM_SEASON}_{w:02d}.json"
        if not p.exists() or (last_week and w > last_week):
            break
        for _ in range(5):
            try:
                rows.extend(json.loads(p.read_text()))
                break
            except (OSError, ValueError):  # being rewritten right now
                time.sleep(5)
        w += 1
    return rows


def row_key(r: dict) -> str:
    return f"{r['season']}|{r['week']}|{r['pos']}|{r['team']}|{r.get('sleeper_id') or r.get('name')}"


# A row's fields that are only known after his game. `sleeper` is Sleeper's projection as stored after
# the game (0 or none for 96-99% of the rows that sat): never a projection, never a model input here.
POST_GAME_FIELDS = ("sleeper", "actual", "played")
PREGAME_SOURCES = ("ledger", "own", "recent")   # the only projections attach() takes
PREGAME_FILE = "sim_proj_pregame.json"
ON_ROSTER = ("ACT", "INA")                      # nflverse weekly roster status: on the 53 (active or inactive)


class LeakError(ValueError):
    """A projection or row that isn't provably pre-kickoff reached a fit."""


def post_game_key(k: str) -> bool:
    return k in POST_GAME_FIELDS or ("sleeper" in k.lower() and k != "sleeper_id")


def pregame_view(r: dict) -> dict:
    """The row as known before kickoff: every post-game field removed."""
    return {k: v for k, v in r.items() if not post_game_key(k)}


def reserve_status(cache: Path | None = None, seasons=range(2020, CONFIRM_SEASON + 1)) -> dict[tuple, str]:
    """{(season, week, sleeper id): nflverse weekly roster status}. A status other than ACT or INA (RES, RET,
    CUT, DEV: not on the 53) is a reserve list: he has no injury-report line, so the packed history serves him
    100%; a live board sees Sleeper's status and rules him out."""
    st = {}
    for y in seasons:
        f = (cache or CACHE) / f"roster_weekly_{y}.csv"
        if not f.exists():
            continue
        with f.open(newline="") as fh:
            for x in csv.DictReader(fh):
                if x.get("sleeper_id") and x.get("game_type") == "REG":
                    st[(y, int(x["week"]), str(x["sleeper_id"]))] = x["status"]
    return st


def on_reserve(r: dict, reserve: dict | None) -> bool:
    x = (reserve or {}).get((r["season"], r["week"], str(r.get("sleeper_id"))))
    return x is not None and x not in ON_ROSTER


def recent_coef(pairs: dict[str, list[tuple]]) -> dict[str, tuple]:
    """Per position, own mean ~ a + b x points a game before the week (both pre-kickoff numbers), for rows
    our own model has no number for. pairs: {pos: [(recent, own mean)]}; 50+ rows or no fallback."""
    out = {}
    for pos, pr in sorted(pairs.items()):
        if len(pr) < 50:
            continue
        mx = sum(x for x, _ in pr) / len(pr)
        my = sum(y for _, y in pr) / len(pr)
        b = sum((x - mx) * (y - my) for x, y in pr) / max(1e-9, sum((x - mx) ** 2 for x, _ in pr))
        out[pos] = (my - b * mx, b)
    return out


def pregame_pick(rows: list[dict], own: dict[str, float], ledger: dict[tuple, float] | None = None) -> dict:
    """{row key: [projection, source]} by the one precedence: the ledger's frozen pre-kickoff mean (only for a
    week it covers in full: one source per week), else our own
    model's walk-forward mean, else a + b x his points a game before the week (K and DEF rows carry none: the
    position's mean of our own numbers). Reads only each row's pre-kickoff
    view (pregame_view), so no post-game field can reach a projection. A week counts only when our own model
    walked it (every row of the week, so the sample is the whole player pool: the ledger holds rostered and
    shown players only) or it is in a season before the first walked one (`recent` for all its rows)."""
    ledger = ledger or {}
    view = [pregame_view(r) for r in rows]
    walked = {(r["season"], r["week"]) for r in view if own.get(row_key(r)) is not None}
    first = min((s for s, _ in walked), default=None)
    pairs = defaultdict(list)
    for r in view:
        v = own.get(row_key(r))
        if v is not None and r.get("recent") is not None:
            pairs[r["pos"]].append((r["recent"], v))
    # One source per week: the ledger's number is the served mean (the Blend's at RB/WR/TE), our own is the Base
    # model's, and their levels differ, so a week takes the ledger only when it holds every walked row of it.
    need, have = defaultdict(int), defaultdict(int)
    for r in view:
        if own.get(row_key(r)) is not None:
            need[(r["season"], r["week"])] += 1
            have[(r["season"], r["week"])] += (r["season"], r["week"], str(r.get("sleeper_id"))) in ledger
    led_weeks = {k for k, n in need.items() if have[k] == n}
    coef = recent_coef(pairs)
    level = defaultdict(list)                # a position whose rows carry no points a game at all (K, DEF):
    for r in view:                           # its level, the mean of our own numbers (a = mean, b = 0)
        if r["pos"] not in pairs and own.get(row_key(r)) is not None:
            level[r["pos"]].append(own[row_key(r)])
    flat = {pos: sum(v) / len(v) for pos, v in level.items() if len(v) >= 50}
    out = {}
    for r in view:
        k = row_key(r)
        in_walk = (r["season"], r["week"]) in walked
        if not in_walk and not (first is not None and r["season"] < first):
            continue
        lv = ledger.get((r["season"], r["week"], str(r.get("sleeper_id"))))
        if lv is not None and (r["season"], r["week"]) in led_weeks:
            out[k] = [round(float(lv), 3), "ledger"]
        elif own.get(k) is not None:
            out[k] = [round(float(own[k]), 3), "own"]
        elif r.get("recent") is not None and r["pos"] in coef:
            a, b = coef[r["pos"]]
            out[k] = [round(max(0.0, a + b * r["recent"]), 3), "recent"]
        elif r["pos"] in flat:
            out[k] = [round(flat[r["pos"]], 3), "recent"]
    return out


def own_means(log=print) -> dict[str, float]:
    """Our own (Base) model's walk-forward mean for every row of its scored seasons, sitters included, fitted
    only on earlier weeks (own_model_eval.walk, no median shift). Offline: numpy. Every row's `sleeper` is
    blanked before the model sees it, so Sleeper's after-the-game number cannot enter even through a new input."""
    import numpy as np
    import calibrate as C
    import own_model as OM
    import own_model_eval as E
    rows = E.augmented_rows(log)
    for r in rows:
        for k in [k for k in r if post_game_key(k) and k not in ("actual", "played")]:
            r[k] = None                      # `actual` and `played` stay: earlier weeks' results are the labels
    D = C.Data(rows, C.opponents())
    D.graded = np.isin(D.season, E.TARGETS) & np.isin(D.pos, sim.POSITIONS)   # predict every row, sitters too
    mean = E.walk(D, E.Cols(D), lambda p: OM.FEATURES[p], calib=False)
    return {row_key(r): float(mean[i]) for i, r in enumerate(rows) if not np.isnan(mean[i])}


def ledger_means(ledger_dir, season: int = CONFIRM_SEASON, weeks=range(1, 19)) -> dict[tuple, float]:
    """{(season, week, sleeper id): the mean if he plays that the board froze before his kickoff}."""
    if not ledger_dir:
        return {}
    import ledger as L
    out = {}
    for w in weeks:
        for pid, e in L.pregame_entries(ledger_dir, season, w).items():
            if e.get("mean_pts") is not None:
                out[(season, w, str(pid))] = float(e["mean_pts"])
    return out


def source_counts(rows: list[dict], proj: dict) -> dict:
    out = defaultdict(lambda: defaultdict(int))
    for r in rows:
        v = proj.get(row_key(r))
        if v is not None:
            out[str(r["season"])][v[1]] += 1
    return {s: dict(v) for s, v in sorted(out.items())}


def pregame_projections(rows: list[dict], work: Path | None = None, ledger_dir=None, refresh: bool = False,
                        log=print) -> dict:
    """{"kind": "pregame", "proj": {row key: [value, source]}, "sources": {season: {source: rows}}}, cached in
    work/sim_proj_pregame.json."""
    path = (work or CACHE) / PREGAME_FILE
    if path.exists() and not refresh:
        doc = json.loads(path.read_text())
        check_pregame(doc.get("proj"))
        return doc
    proj = pregame_pick(rows, own_means(log), ledger_means(ledger_dir))
    doc = {"version": 2, "kind": "pregame", "built": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "sources": source_counts(rows, proj), "proj": proj}
    path.write_text(json.dumps(doc))
    return doc


def check_pregame(proj) -> None:
    """Refuse anything but {key: [value, source in PREGAME_SOURCES]}: the old .cache/sim_proj.json (plain
    numbers from the matrix, which reads Sleeper's after-the-game projection) fails here."""
    if not isinstance(proj, dict) or not proj:
        raise LeakError("no pre-kickoff projections: run `python scripts/sim_fit.py proj`")
    for k, v in proj.items():
        if v is None:
            continue
        if not (isinstance(v, (list, tuple)) and len(v) == 2 and v[1] in PREGAME_SOURCES):
            raise LeakError(f"projection for {k} has no pre-kickoff source tag ({v!r}): .cache/sim_proj.json reads "
                            "Sleeper's projection as stored after the game; use sim_fit.pregame_projections")


def require_pregame(rows: list[dict]) -> None:
    """Every fitted row came through attach() with a pre-kickoff projection."""
    bad = next((r for r in rows if r.get("src") not in PREGAME_SOURCES), None)
    if bad is not None:
        raise LeakError(f"a row without a pre-kickoff projection source reached a live fit: {bad.get('name')} "
                        f"{bad.get('season')} W{bad.get('week')} ({bad.get('src')!r})")


def board_projections(rows: list[dict], refresh: bool = False) -> dict[str, float]:
    """LEAKED, benchmark only (never a fit): the decision matrix's walk-forward value. The matrix reads the
    row's `sleeper`, Sleeper's projection as stored after the game, so a row that sat reads about 0. attach()
    takes it only with leaked_ok=True, and write_params refuses such rows."""
    path = CACHE / "sim_proj.json"
    if path.exists() and not refresh:
        cached = json.loads(path.read_text())
        if all(row_key(r) in cached for r in rows):
            return cached
    import matrix as M
    choice, helped = M.load_selection()
    weeks = sorted({(r["season"], r["week"]) for r in rows})
    by_week = defaultdict(list)
    for r in rows:
        by_week[(r["season"], r["week"])].append(r)
    out, before = {}, []
    for s, w in weeks:
        t = time.time()
        models = M.Models(before, s, helped) if before else None
        for r in by_week[(s, w)]:
            v = models.predict(r, choice.get(r["pos"], "all"))[0] if models else None
            if v is None:
                v = r.get("sleeper") if r.get("sleeper") is not None else M.base_value(r)
            out[row_key(r)] = round(v, 3) if v is not None else None
        before.extend(by_week[(s, w)])
        print(f"proj {s} W{w}: {len(by_week[(s, w)])} rows ({time.time() - t:.1f}s)", flush=True)
    path.write_text(json.dumps(out))
    return out


def attach(rows: list[dict], proj: dict, reserve: dict | None = None, leaked_ok: bool = False) -> list[dict]:
    """Rows in sim.fit's format: proj (if he plays), p_play, played, actual (0 if he sat), src.

    proj: pregame_projections()["proj"], {row key: [value, source]}. Plain numbers (the old sim_proj.json)
    raise LeakError unless leaked_ok (a before/after benchmark; such rows carry src "leaked" and can't be
    written as live parameters). reserve: reserve_status(); a player on a reserve list that week is ruled
    out (p_play 0, `reserve` True), so he is no "player with no listing who sat".

    A kicker who sat while another kicker played for his team that week was
    released or replaced, not a starter who missed a game: on a live board he'd
    no longer be on that team, so he isn't a sample of "kickers who sit"."""
    if not leaked_ok:
        check_pregame(proj)
    kicked = {(r["season"], r["week"], r["team"]) for r in rows if r["pos"] == "K" and r.get("played")}
    out = []
    for r in rows:
        v = proj.get(row_key(r))
        src = "leaked"
        if isinstance(v, (list, tuple)):
            v, src = v
        if v is None or r["pos"] not in sim.POSITIONS:
            continue
        if not r.get("sleeper_id"):
            continue  # no Sleeper id (e.g. an unmapped rookie): his result is unknown, not a zero
        if r["pos"] == "K" and not r.get("played") and (r["season"], r["week"], r["team"]) in kicked:
            continue
        res = on_reserve(r, reserve)
        out.append({"season": r["season"], "week": r["week"], "pos": r["pos"], "team": r["team"],
                    "sleeper_id": r.get("sleeper_id"), "name": r.get("name"), "proj": v, "src": src,
                    "p_play": 0.0 if res else (r.get("p_play", 1.0) if r.get("p_play") is not None else 1.0),
                    "played": bool(r.get("played")), "actual": (r.get("actual") or 0.0) if r.get("played") else 0.0,
                    **({"reserve": True} if res else {})})
    return out


def opponents() -> dict[tuple, str]:
    """(season, week, team) -> opponent, from the nflverse schedule (read-only cache)."""
    out = {}
    with (CACHE / "games.csv").open(newline="") as fh:
        for g in csv.DictReader(fh):
            if g["game_type"] != "REG" or int(g["season"]) < 2020:
                continue
            s, w = int(g["season"]), int(g["week"])
            out[(s, w, g["home_team"])] = g["away_team"]
            out[(s, w, g["away_team"])] = g["home_team"]
    return out


# ---------------------------------------------------------------------------
# Correlations from normal scores
# ---------------------------------------------------------------------------
def normal_scores(rows: list[dict]) -> list[dict]:
    """z = Phi^-1 of each healthy result under its point-in-time marginal: for
    season s the marginal is fitted on seasons before s (2020 uses itself)."""
    fitted = {}
    out = []
    for r in rows:
        if not r["played"]:
            continue
        s = r["season"]
        if s not in fitted:
            fitted[s] = sim.fit(rows, s, 1) if s > 2020 else sim.fit(rows, 2021, 1)
        m = sim.Marginal(fitted[s]["marginals"][r["pos"]], fitted[s].get("spread", {}).get(r["pos"], 1.0))
        u = m.cdf_healthy(r["proj"], r["actual"])
        out.append({**r, "z": sim.norm_ppf(min(max(u, 1e-4), 1 - 1e-4))})
    return out


def pairs(zrows: list[dict], opp: dict) -> dict[str, list[tuple]]:
    """Pair type -> [(season, week, z1, z2)] for fantasy-relevant players who both played."""
    by_game = defaultdict(list)
    for r in zrows:
        if not sim.relevant(r["pos"], r["proj"]):
            continue
        o = opp.get((r["season"], r["week"], r["team"]))
        if not o:
            continue
        r = {**r, "opp": o}
        by_game[(r["season"], r["week"], min(r["team"], o))].append(r)
    out = defaultdict(list)
    for (s, w, _), ps in by_game.items():
        for i in range(len(ps)):
            for j in range(i + 1, len(ps)):
                k = sim.pair_key(ps[i], ps[j])
                if k:
                    out[k].append((s, w, ps[i]["z"], ps[j]["z"]))
    return out


def pearson(xs: list[tuple], weights: list[float] | None = None) -> float | None:
    if len(xs) < 3:
        return None
    w = weights or [1.0] * len(xs)
    tw = sum(w)
    ma = sum(wi * a for wi, (_, _, a, _) in zip(w, xs)) / tw
    mb = sum(wi * b for wi, (_, _, _, b) in zip(w, xs)) / tw
    sab = sum(wi * (a - ma) * (b - mb) for wi, (_, _, a, b) in zip(w, xs))
    saa = sum(wi * (a - ma) ** 2 for wi, (_, _, a, _) in zip(w, xs))
    sbb = sum(wi * (b - mb) ** 2 for wi, (_, _, _, b) in zip(w, xs))
    return sab / math.sqrt(saa * sbb) if saa and sbb else None


def corr_table(pr: dict[str, list[tuple]]) -> list[dict]:
    rows = []
    for k, xs in sorted(pr.items()):
        hist = [x for x in xs if x[0] < CONFIRM_SEASON]
        early = [x for x in hist if x[0] <= 2022]
        late = [x for x in hist if 2023 <= x[0]]
        cur = [x for x in xs if x[0] == CONFIRM_SEASON]
        r = pearson(hist)
        rows.append({"pair": k, "label": sim.PAIR_LABELS.get(k, k), "n": len(hist),
                     "r": r and round(r, 3), "se": round((1 - (r or 0) ** 2) / math.sqrt(max(len(hist), 1)), 3),
                     "r_2020_22": (lambda v: v and round(v, 3))(pearson(early)), "n_2020_22": len(early),
                     "r_2023_25": (lambda v: v and round(v, 3))(pearson(late)), "n_2023_25": len(late),
                     "r_2026": (lambda v: v and round(v, 3))(pearson(cur)), "n_2026": len(cur)})
    return rows


def corr_fit(pr: dict[str, list[tuple]], season: int, week: int) -> dict[str, float]:
    """Season-weighted (data policy) correlation per pair type from games before
    (season, week), shrunk toward 0 for small samples."""
    out = {}
    for k, xs in pr.items():
        use = [x for x in xs if x[0] < season or (x[0] == season and x[1] < week)]
        if len(use) < 30:
            continue
        cnt = defaultdict(int)
        for x in use:
            cnt[x[0]] += 1
        shares = {y: sim.season_share(y, season) for y in cnt}
        tot = sum(shares.values()) or 1.0
        wts = [shares[x[0]] / tot / cnt[x[0]] for x in use]
        r = pearson(use, wts)
        if r is None:
            continue
        out[k] = round(r * len(use) / (len(use) + sim.CORR_SHRINK_N), 4)
    return out


# ---------------------------------------------------------------------------
# Player coverage
# ---------------------------------------------------------------------------
def coverage(rows: list[dict], season: int, weeks: list[int], spread: dict | None = None,
             pr: dict | None = None) -> dict:
    """Share of results below p10 and above p90, per position, walk-forward."""
    res = defaultdict(lambda: {"n": 0, "below": 0, "above": 0, "inside_sum": 0})
    for w in weeks:
        params = sim.fit(rows, season, w)
        if spread:
            params["spread"] = spread
        for r in rows:
            if r["season"] != season or r["week"] != w or r["p_play"] <= 0 or not sim.relevant(r["pos"], r["proj"]):
                continue
            rg = sim.player_range(r["pos"], r["proj"], r["p_play"], params)
            for key in (r["pos"], "all"):
                c = res[key]
                c["n"] += 1
                c["below"] += r["actual"] < rg["p10"] - 1e-9
                c["above"] += r["actual"] > rg["p90"] + 1e-9
    return {k: {"n": v["n"], "below_p10": round(v["below"] / v["n"], 3), "above_p90": round(v["above"] / v["n"], 3)}
            for k, v in sorted(res.items()) if v["n"]}


# ---------------------------------------------------------------------------
# League matchups
# ---------------------------------------------------------------------------
def sleeper_json(path: str, name: str, max_age: float = 30 * 86400):
    f = CACHE / f"sim_{name}.json"
    if f.exists() and time.time() - f.stat().st_mtime < max_age:
        return json.loads(f.read_text())
    req = urllib.request.Request("https://api.sleeper.app/v1" + path, headers={"User-Agent": "fantasy-coach"})
    for i in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                body = resp.read()
            break
        except Exception:  # noqa: BLE001
            if i == 3:
                raise
            time.sleep(2 * (i + 1))
    f.write_bytes(body)
    return json.loads(body)


def league_weeks(season: int, weeks: list[int]) -> dict[int, list[dict]]:
    if season == CONFIRM_SEASON:
        lid = json.loads((ROOT / "config.json").read_text())["league_id"]
        out = {}
        for w in weeks:
            p = CACHE / f"sleeper_league_{lid}_matchups_{w}.json"
            out[w] = json.loads(p.read_text()) if p.exists() else sleeper_json(f"/league/{lid}/matchups/{w}", f"matchups_{season}_{w}", 86400)
        return out
    lid = LEAGUES[season]
    return {w: sleeper_json(f"/league/{lid}/matchups/{w}", f"matchups_{season}_{w}") for w in weeks}


def sleeper_players() -> dict:
    return json.loads((CACHE / "sleeper_players.json").read_text())


def sleeper_proj_points(season: int, week: int, scoring: dict) -> dict[str, float]:
    """Sleeper's own projection, league-scored: the fallback for a starter the
    matrix has no row for (e.g. back from a long absence)."""
    out = {}
    for pos in sim.POSITIONS:
        f = CACHE / f"sleeper_root_projections_nfl_{season}_{week}_season_type_regular_position_5B_5D_{pos}.json"
        if not f.exists():
            continue
        for r in json.loads(f.read_text()):
            st = r.get("stats") or {}
            if r.get("player_id") and st:
                out[r["player_id"]] = sum(v * scoring[k] for k, v in st.items() if k in scoring and isinstance(v, (int, float)))
    return out


def lineup_players(m: dict, by_id: dict, players: dict, fallback: dict, opp: dict, season: int, week: int) -> tuple[list, int]:
    out, missing = [], 0
    for pid in m.get("starters") or []:
        if not pid or pid == "0":
            continue
        r = by_id.get(pid)
        if r:
            out.append({"pos": r["pos"], "team": r["team"], "opp": opp.get((season, week, r["team"])),
                        "proj": r["proj"], "p_play": r["p_play"]})
            continue
        sp = players.get(pid, {})
        pos = sp.get("position") or ("DEF" if pid.isalpha() else None)
        team = sim.nflverse_team(sp.get("team") or (pid if pos == "DEF" else None))
        missing += 1
        if pos in sim.POSITIONS and fallback.get(pid):
            out.append({"pos": pos, "team": team, "opp": opp.get((season, week, team)), "proj": fallback[pid], "p_play": 1.0})
    return out, missing


def team_points(m: dict, by_id: dict) -> float:
    """A fantasy team's week under this league's current scoring: Sleeper's
    stat lines scored with today's settings (2025 also scored defensive return
    yards, worth ~7 points a week to a DEF), the league's own number otherwise."""
    pp = m.get("players_points") or {}
    return round(sum(by_id[p]["actual"] if p in by_id else pp.get(p, 0.0)
                     for p in m.get("starters") or [] if p and p != "0"), 2)


def brier(rows: list[dict], season: int, weeks: list[int], spread: dict | None = None,
          pr: dict | None = None, corr_scale: float = 1.0, n: int = 5000, opp: dict | None = None,
          dnp_factor: float = 1.0) -> dict:
    """Win odds for every league matchup in those weeks against the result."""
    opp = opp or opponents()
    players = sleeper_players()
    scoring = sim_scoring()
    games = league_weeks(season, weeks)
    out = {"n": 0, "brier": 0.0, "coin": 0.0, "logloss": 0.0, "median_brier": 0.0, "median_n": 0,
           "missing_starters": 0, "starters": 0, "favourite_won": 0, "detail": [],
           "dnp_real": 0, "dnp_expected": 0.0, "league_points_match": 0}
    for w in weeks:
        params = sim.fit(rows, season, w)
        params["lineup_dnp_factor"] = dnp_factor
        if spread:
            params["spread"] = spread
        if pr is not None:
            params["corr"] = {k: v * corr_scale for k, v in corr_fit(pr, season, w).items()}
        by_id = {r["sleeper_id"]: r for r in rows if r["season"] == season and r["week"] == w and r.get("sleeper_id")}
        fb = sleeper_proj_points(season, w, scoring)
        teams = {}
        for m in games[w]:
            lp, miss = lineup_players(m, by_id, players, fb, opp, season, w)
            m = {**m, "points": team_points(m, by_id), "league_points": m.get("points")}
            out["league_points_match"] += abs(m["points"] - (m["league_points"] or 0)) < 0.05
            teams[m["roster_id"]] = (m, lp)
            out["missing_starters"] += miss
            out["starters"] += len([p for p in m.get("starters") or [] if p and p != "0"])
            for pid in m.get("starters") or []:
                r = by_id.get(pid)
                if r:
                    mg = sim._marginal(r["pos"], params)
                    out["dnp_expected"] += 1 - sim.play_prob(r["p_play"], mg.dnp(r["proj"]))
                    out["dnp_real"] += not r["played"]
        league_lineups = [lp for _, lp in teams.values()]
        pts = sorted(m.get("points") or 0 for m, _ in teams.values())
        med = statistics.median(pts)
        by_match = defaultdict(list)
        for rid, (m, lp) in teams.items():
            if m.get("matchup_id"):
                by_match[m["matchup_id"]].append(rid)
        for mid, rids in by_match.items():
            if len(rids) != 2:
                continue
            a, b = rids
            ma, la = teams[a]
            mb, lb = teams[b]
            if not (ma.get("points") or mb.get("points")):
                continue
            res = sim.simulate_matchup(la, lb, league_lineups, n=n, seed=7, params=params)
            p = res["win_prob"]
            y = 1.0 if ma["points"] > mb["points"] else 0.0 if ma["points"] < mb["points"] else 0.5
            out["n"] += 1
            out["brier"] += (p - y) ** 2
            out["coin"] += 0.25
            pc = min(max(p, 1e-3), 1 - 1e-3)
            out["logloss"] += -(y * math.log(pc) + (1 - y) * math.log(1 - pc))
            out["favourite_won"] += (p > 0.5) == (y == 1.0) if p != 0.5 else 0.5
            # Beat the median, for both teams.
            for key, mm in (("beat_median_prob", ma), ("their_beat_median_prob", mb)):
                ym = 1.0 if mm["points"] > med else 0.0
                out["median_brier"] += (res[key] - ym) ** 2
                out["median_n"] += 1
            out["detail"].append({"week": w, "p": round(p, 3), "y": y, "proj": [round(res["my_mean"], 1), round(res["their_mean"], 1)],
                                  "actual": [ma["points"], mb["points"]], "p10": [res["my_p10"], res["their_p10"]],
                                  "p90": [res["my_p90"], res["their_p90"]]})
    k = out["n"] or 1
    team_scores = [(d["actual"][i], d["p10"][i], d["p90"][i]) for d in out["detail"] for i in (0, 1)]
    return {"n": out["n"], "brier": round(out["brier"] / k, 4), "coin_flip": 0.25, "logloss": round(out["logloss"] / k, 4),
            "favourite_won": round(out["favourite_won"] / k, 3),
            "beat_median_brier": round(out["median_brier"] / max(out["median_n"], 1), 4), "beat_median_n": out["median_n"],
            "team_below_p10": round(sum(a < lo for a, lo, _ in team_scores) / max(len(team_scores), 1), 3),
            "team_above_p90": round(sum(a > hi for a, _, hi in team_scores) / max(len(team_scores), 1), 3),
            "team_n": len(team_scores),
            "missing_starters": out["missing_starters"], "starters": out["starters"],
            "starter_dnp": out["dnp_real"], "starter_dnp_expected": round(out["dnp_expected"], 1),
            "teams_matching_league_points": out["league_points_match"], "detail": out["detail"]}


def sim_scoring() -> dict:
    lid = json.loads((ROOT / "config.json").read_text())["league_id"]
    p = CACHE / f"sim_league_{lid}.json"
    return sleeper_json(f"/league/{lid}", f"league_{lid}", 86400)["scoring_settings"] if not p.exists() \
        else json.loads(p.read_text())["scoring_settings"]


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------
def _pct(x):
    return "–" if x is None else f"{x * 100:.1f}%"


def _r(x):
    return "–" if x is None else f"{x:+.2f}"


def write_report(res: dict) -> None:
    t, c, sel = res["tune"], res["confirm"], res["select"]
    b = c["brier"]
    d = [(x["p"] - x["y"]) ** 2 - 0.25 for x in b["detail"]]
    se = statistics.stdev(d) / math.sqrt(len(d)) if len(d) > 1 else 0.0
    corr = [r for r in res["corr_table"] if r["n"] >= 30]
    by = {r["pair"]: r for r in corr}

    def pooled(keys, col="r", ncol="n"):
        xs = [(by[k][col], by[k][ncol]) for k in keys if k in by and by[k][col] is not None]
        n = sum(w for _, w in xs)
        return (sum(v * w for v, w in xs) / n if n else None), n

    skill_def = ["opp:RB-DEF", "opp:WR-DEF", "opp:TE-DEF"]
    opp_skill = ["opp:RB-RB", "opp:RB-WR", "opp:RB-TE", "opp:WR-WR", "opp:WR-TE", "opp:TE-TE"]
    L = []
    w = L.append
    w("# Floor, ceiling and win odds: method and calibration\n")
    w(f"Built by `python scripts/sim_fit.py all` ({time.strftime('%Y-%m-%d', time.gmtime())}). Runtime: `scripts/sim.py` "
      "(standard library), parameters in `data/sim_params.json`.\n")
    w("## Method\n")
    w("- **Projection.** For every player-week since 2020 the board's own projection if he plays (the decision matrix "
      "with the chosen design, fitted walk-forward on rows before that week), its chance of playing (`p_play`, from "
      "the injury report) and what he scored (Sleeper stat lines, league scoring).")
    w("- **Player distribution.** Per position and projection level (e.g. WR 0–3, 3–6, … 19+), the empirical "
      "distribution of actual ÷ projection among players who played, kept as 100 quantiles and interpolated between "
      "levels. Weighted by the data policy (current season 50%, then 20/12/8/5/3/2%), fitted only on weeks before the "
      "one predicted. Not playing is a separate zero: `p_play`, capped by the learned chance that a player with no "
      "designation still sits. `player_range(pos, proj, p_play)` returns the 10th/50th/90th percentile and mean of "
      "that mixture.")
    w("- **Correlations.** Each healthy result becomes a normal score, z = Φ⁻¹(F(actual)), under its own "
      "point-in-time distribution. Pearson correlation of z for every pair of fantasy-relevant players (QB 10+, "
      "RB/WR/TE 5+ projected, all K and DEF) in the same game, by position pair and same team vs opponents. The sim "
      "uses a season-weighted estimate shrunk toward 0 by n/(n+100).")
    w("- **Simulation.** Gaussian copula: one correlated normal per player (Cholesky per NFL game; a non-PSD block is "
      "repaired by eigenvalue clipping), mapped through his own quantile function; an independent draw decides whether "
      "he plays. 20,000 weeks, seeded (`seed=7`), so the same board gives the same odds. Win % counts ties as half; "
      "beat-the-median compares with the median of all 12 teams' totals in the same simulated week.")
    w(f"- **Selection protocol.** Everything tunable was chosen on 2025 (weeks {SELECT_WEEKS[0]}–{SELECT_WEEKS[-1]}) "
      f"and then run once on 2026 weeks {CONFIRM_WEEKS[0]}–{CONFIRM_WEEKS[-1]}, untouched.\n")

    w("## Correlations (normal scores, 2020–2025)\n")
    w("n = player pairs; SE ≈ (1 − r²)/√n, an underestimate because pairs within a game share players. "
      "Stability: the same correlation on 2020–2022 and 2023–2025, and 2026 to date (not used for the table's r).\n")
    w("| Pair | n | r | SE | 2020–22 | 2023–25 | 2026 (n) |")
    w("|---|---:|---:|---:|---:|---:|---:|")
    for r in sorted(corr, key=lambda r: -abs(r["r"] or 0)):
        w(f"| {r['label']} (`{r['pair']}`) | {r['n']:,} | {_r(r['r'])} | {r['se']:.3f} | {_r(r['r_2020_22'])} | "
          f"{_r(r['r_2023_25'])} | {_r(r['r_2026'])} ({r['n_2026']}) |")
    unstable = [r for r in corr if r["r_2020_22"] is not None and r["r_2023_25"] is not None
                and abs(r["r_2020_22"] - r["r_2023_25"]) > 2 * math.hypot(r["se"], r["se"]) * math.sqrt(2)]
    w("")
    w(f"Stable: {len(corr) - len(unstable)} of {len(corr)} pair types differ between 2020–22 and 2023–25 by less "
      f"than two standard errors" + (f"; the exceptions are {', '.join(r['label'] for r in unstable)}." if unstable else ".")
      + " Pairs with fewer than 30 games (two QBs or two kickers on one team) are left out.\n")

    w("## Tuned on 2025\n")
    w(f"- **Spread** (scales each distribution around its median), chosen per position so 10% fall below p10 and 10% "
      f"above p90 on 2025: {', '.join(f'{p} {v:g}' for p, v in t['spread'].items())}. "
      f"Grid {SPREADS}; 1.0 = the fitted distribution as is.")
    w(f"- **Starters who sit.** Of 2025 league starters, {t['corr_scales'][str(t['corr_scale'])]['starter_dnp']} did not play against "
      f"{t['corr_scales'][str(t['corr_scale'])]['starter_dnp_expected']} expected from `p_play`: managers bench players ruled out "
      f"before their game. In matchups only {t['lineup_dnp_factor']:.2f}× the chance of a zero reaches a final lineup "
      "(player ranges on roster cards keep the full chance).")
    w(f"- **Correlation scale**: {t['corr_scale']:g} (grid {CORR_SCALES}; another scale had to beat 1.0 by 0.002 Brier).\n")
    w("| Correlation scale | Brier | Log loss | Favourite won |")
    w("|---:|---:|---:|---:|")
    for k, v in t["corr_scales"].items():
        w(f"| {k} | {v['brier']:.4f} | {v['logloss']:.4f} | {_pct(v['favourite_won'])} |")
    nf = t["brier_without_dnp_factor"]
    w(f"\nWithout the starters-who-sit factor: Brier {nf['brier']:.4f}. 2025 matchups: {t['corr_scales']['1.0']['n']}.\n")

    w("## Player ranges: coverage\n")
    w("Share of results below the 10th and above the 90th percentile (target 10% each, 20% outside). Fantasy-relevant "
      "players (QB 10+, RB/WR/TE 5+, all K and DEF) with any chance of playing; a non-playing player scores 0.\n")
    w("| Position | 2026 n | Below p10 | Above p90 | Outside | 2026 with spread 1.0 (below / above) | 2025 (selection) |")
    w("|---|---:|---:|---:|---:|---:|---:|")
    for pos in list(sim.POSITIONS) + ["all"]:
        x, raw, s5 = c["coverage"].get(pos), c["coverage_raw"].get(pos), sel["coverage"].get(pos)
        if not x:
            continue
        w(f"| {pos} | {x['n']:,} | {_pct(x['below_p10'])} | {_pct(x['above_p90'])} | "
          f"{_pct(x['below_p10'] + x['above_p90'])} | {_pct(raw['below_p10'])} / {_pct(raw['above_p90'])} | "
          f"{_pct(s5['below_p10'])} / {_pct(s5['above_p90'])} |")
    w("")

    w(f"## Matchup win odds: 2026 weeks {CONFIRM_WEEKS[0]}–{CONFIRM_WEEKS[-1]} (untouched)\n")
    ind, nfc = c["brier_independent"], c["brier_without_dnp_factor"]
    w(f"Every league matchup ({b['n']}), each team's final starters, projections as the board would have had them "
      f"before kickoff. {b['missing_starters']} of {b['starters']} starters had no matrix row and used Sleeper's "
      f"projection. Team totals are league scoring of Sleeper's stat lines ({b['teams_matching_league_points']} of "
      f"{2 * b['n']} team-weeks match the league's own score to 0.05).\n")
    w("| Model | Brier | vs coin flip (0.25) | Log loss | Favourite won | Team totals below p10 / above p90 |")
    w("|---|---:|---:|---:|---:|---:|")
    for label, x, extra in (("Simulation (chosen)", b, f" ± {se:.4f}"), ("Players independent (no correlations)", ind, ""),
                            ("Without the starters-who-sit factor", nfc, "")):
        w(f"| {label} | {x['brier']:.4f} | {x['brier'] - 0.25:+.4f}{extra} | {x['logloss']:.4f} | "
          f"{_pct(x['favourite_won'])} | {_pct(x['team_below_p10'])} / {_pct(x['team_above_p90'])} |")
    w("| Coin flip | 0.2500 | 0 | 0.6931 | – | – |\n")
    w(f"Plainly: the odds beat a coin flip by {0.25 - b['brier']:.3f} Brier, about one standard error, so with 54 "
      f"matchups the edge is real-looking but not proven. Neither the correlations nor the starters-who-sit factor "
      f"measurably changes win odds (differences of {b['brier'] - ind['brier']:+.4f} and {b['brier'] - nfc['brier']:+.4f}, "
      f"far inside the noise; both were fixed on 2025 before 2026 was scored). Correlations matter for the spread of a "
      f"team's total and for stacks, not for which of two average lineups is favoured.\n")
    w(f"± is one standard error of the Brier difference over {len(d)} matchups. Beat-the-median odds: Brier "
      f"{b['beat_median_brier']:.4f} over {b['beat_median_n']} team-weeks (coin flip 0.25). Team totals: "
      f"{_pct(b['team_below_p10'])} below the team's p10 and {_pct(b['team_above_p90'])} above its p90 "
      f"({b['team_n']} team-weeks).\n")
    s25 = sel["brier"]
    w(f"For reference, 2025 (used for choosing): Brier {s25['brier']:.4f}, favourite won {_pct(s25['favourite_won'])}, "
      f"team totals {_pct(s25['team_below_p10'])} below p10 / {_pct(s25['team_above_p90'])} above p90.\n")

    w("## Compared with the league mate's tool\n")
    dq = by.get("opp:QB-DEF", {})
    ds, dsn = pooled(skill_def)
    os_, osn = pooled(opp_skill)
    qq = by.get("same:QB-WR", {})
    w("| | League mate | Ours (2020–2025, n) |")
    w("|---|---:|---:|")
    w(f"| DEF vs the QB it faces | −0.35 | {_r(dq.get('r'))} ({dq.get('n', 0):,}) |")
    w(f"| DEF vs opposing RB/WR/TE | −0.12 | {_r(ds)} ({dsn:,}) |")
    w(f"| QB and his WR / TE / RB | not stated | {_r(qq.get('r'))} / {_r(by.get('same:QB-TE', {}).get('r'))} / "
      f"{_r(by.get('same:QB-RB', {}).get('r'))} |")
    w(f"| RB and RB, same team | not stated | {_r(by.get('same:RB-RB', {}).get('r'))} |")
    w(f"| QB vs QB, same game | not stated | {_r(by.get('opp:QB-QB', {}).get('r'))} |")
    w(f"| Skill vs skill, opponents | not stated | {_r(os_)} ({osn:,}) |")
    all26 = c["coverage"]["all"]
    w(f"| Results outside the 10–90 range | “should be ~20%” | {_pct(all26['below_p10'] + all26['above_p90'])} "
      f"on 2026 (untouched) |")
    w(f"| Simulated weeks | 20,000 | 20,000, seeded |\n")
    w("Differences in approach: ranges here come from the observed distribution of results at each projection level "
      "(skewed: a WR's ceiling sits further above his projection than his floor sits below), not a fitted normal; "
      "every correlation is split by position pair and side of the ball and reported with its sample size and "
      "stability; not playing is a separate zero tied to the injury report; and both the ranges and the win odds are "
      "scored on games the parameters never saw.\n")
    w("## Caveats\n")
    w(f"- League matchups are few ({b['n']} in the confirmation weeks), so a Brier difference smaller than about "
      f"{2 * se:.3f} (two standard errors) is within noise.")
    w("- Final starters are used for every team. Managers set them after inactives, so starters sit less than "
      "`p_play` implies; the factor above corrects the average, not who gets swapped in (a bench player usually "
      "scores less).")
    w("- In the backtest Sleeper's projection (a matrix factor) is its last snapshot, which can already know who is "
      "inactive; live boards built days earlier carry more uncertainty than the backtest shows.")
    w("- 2025 league outcomes are rescored with today's settings (2025 also gave defenses return-yard points).")
    w("- Kickers have no injury model (`p_play` is always 1), so their learned chance of sitting includes released "
      "and injured kickers.")
    REPORT.write_text("\n".join(L) + "\n")
    print(f"wrote {REPORT.relative_to(ROOT)}")


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------
SPREADS = [0.8, 0.9, 1.0, 1.1, 1.2]
CORR_SCALES = [0.0, 0.5, 1.0, 1.5]


def strip(d: dict) -> dict:
    return {k: v for k, v in d.items() if k != "detail"}


def tune(rows: list[dict], pr: dict) -> dict:
    """Chosen on 2025 only: the spread per position (player coverage), the share
    of would-be zeros that reach final lineups, then the correlation scale (Brier)."""
    spread = {}
    grid = {k: coverage(rows, SELECT_SEASON, SELECT_WEEKS, spread={p: k for p in sim.POSITIONS}) for k in SPREADS}
    for pos in sim.POSITIONS:
        def err(k):
            c = grid[k][pos]
            return abs(c["below_p10"] - 0.1) + abs(c["above_p90"] - 0.1)
        spread[pos] = min(SPREADS, key=lambda k: (err(k), abs(k - 1.0)))
    opp = opponents()
    base = brier(rows, SELECT_SEASON, SELECT_WEEKS, spread, pr, 1.0, n=1000, opp=opp)
    factor = round(base["starter_dnp"] / base["starter_dnp_expected"], 2) if base["starter_dnp_expected"] else 1.0
    print("starters who sat", base["starter_dnp"], "expected", base["starter_dnp_expected"], "factor", factor, flush=True)
    scales = {}
    for c in CORR_SCALES:
        scales[str(c)] = strip(brier(rows, SELECT_SEASON, SELECT_WEEKS, spread, pr, c, n=4000, opp=opp, dnp_factor=factor))
        print("corr scale", c, scales[str(c)], flush=True)
    no_factor = strip(brier(rows, SELECT_SEASON, SELECT_WEEKS, spread, pr, 1.0, n=4000, opp=opp, dnp_factor=1.0))
    # The estimated correlations stand (scale 1) unless another scale is clearly
    # better on 2025: 78 matchups can't separate small differences from noise.
    best = min(CORR_SCALES, key=lambda c: (scales[str(c)]["brier"], abs(c - 1.0)))
    if scales[str(best)]["brier"] > scales["1.0"]["brier"] - 0.002:
        best = 1.0
    return {"spread": spread, "corr_scale": best, "lineup_dnp_factor": factor,
            "coverage_grid": {str(k): v for k, v in grid.items()}, "corr_scales": scales,
            "brier_without_dnp_factor": no_factor}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["proj", "corr", "tune", "confirm", "params", "all", "report"])
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--work", default=str(CACHE), help="where sim_proj_pregame.json and sim_results.json are written")
    ap.add_argument("--ledger", help="a checkout of the ledger branch (frozen pregame means)")
    args = ap.parse_args()
    global RESULTS
    work = Path(args.work)
    work.mkdir(parents=True, exist_ok=True)
    raw = load_rows()
    doc = pregame_projections(raw, work, args.ledger, refresh=args.refresh)
    print("pre-kickoff projection sources by season:", doc["sources"], flush=True)
    rows = attach(raw, doc["proj"], reserve_status())
    print("reserve-list rows ruled out:", sum(1 for r in rows if r.get("reserve")), flush=True)
    opp = opponents()
    if args.cmd == "proj":
        return
    old = RESULTS                            # the tuned spread and factor carry over from the last full run
    RESULTS = work / RESULTS.name
    src = RESULTS if RESULTS.exists() else old
    results = json.loads(src.read_text()) if src.exists() else {}
    zrows = normal_scores(rows)
    pr = pairs(zrows, opp)
    if args.cmd in ("corr", "all"):
        results["corr_table"] = corr_table(pr)
        for r in results["corr_table"]:
            print(r)
    if args.cmd in ("tune", "all"):
        results["tune"] = tune(rows, pr)
        RESULTS.write_text(json.dumps(results, indent=1))
        print("tuned", {k: v for k, v in results["tune"].items() if k in ("spread", "corr_scale", "lineup_dnp_factor")})
    if args.cmd in ("confirm", "all"):
        t = results["tune"]
        f = t["lineup_dnp_factor"]
        results["confirm"] = {
            "coverage": coverage(rows, CONFIRM_SEASON, CONFIRM_WEEKS, spread=t["spread"]),
            "coverage_raw": coverage(rows, CONFIRM_SEASON, CONFIRM_WEEKS),
            "brier": brier(rows, CONFIRM_SEASON, CONFIRM_WEEKS, t["spread"], pr, t["corr_scale"], n=20000, opp=opp,
                           dnp_factor=f),
            "brier_independent": strip(brier(rows, CONFIRM_SEASON, CONFIRM_WEEKS, t["spread"], pr, 0.0, n=5000,
                                             opp=opp, dnp_factor=f)),
            "brier_without_dnp_factor": strip(brier(rows, CONFIRM_SEASON, CONFIRM_WEEKS, t["spread"], pr,
                                                    t["corr_scale"], n=5000, opp=opp, dnp_factor=1.0)),
        }
        results["select"] = {
            "coverage": coverage(rows, SELECT_SEASON, SELECT_WEEKS, spread=t["spread"]),
            "brier": t["corr_scales"][str(t["corr_scale"])],
        }
        c = results["confirm"]
        print("confirm coverage", c["coverage"])
        print("confirm brier", strip(c["brier"]))
    if args.cmd in ("params", "all"):
        results["params"] = write_params(rows, pr, results.get("tune", {}))
    RESULTS.write_text(json.dumps(results, indent=1))
    if args.cmd in ("all", "report"):
        write_report(results)


def write_params(rows: list[dict], pr: dict, t: dict) -> dict:
    """Live parameters: every season to date, current season weighted most."""
    require_pregame(rows)
    s = CONFIRM_SEASON
    w = max(r["week"] for r in rows if r["season"] == s) + 1
    params = sim.fit(rows, s, w)
    params["spread"] = t.get("spread", {})
    params["lineup_dnp_factor"] = t.get("lineup_dnp_factor", 1.0)
    scale = t.get("corr_scale", 1.0)
    params["corr"] = {k: round(v * scale, 4) for k, v in sorted(corr_fit(pr, s, w).items())}
    src = defaultdict(int)
    for r in rows:
        src[r["src"]] += 1
    params["fitted"] = {"season": s, "through_week": w - 1, "corr_scale": scale,
                        "projection": {"kind": "pregame", "sources": dict(sorted(src.items())),
                                       "reserve_out": sum(1 for r in rows if r.get("reserve"))},
                        "built": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    sim.PARAMS_PATH.write_text(json.dumps(params, separators=(",", ":")))
    print(f"wrote {sim.PARAMS_PATH.relative_to(ROOT)} (through {s} W{w - 1})")
    import assets
    assets.note_written(sim.PARAMS_PATH)
    return {"through_week": w - 1, "corr": params["corr"]}


if __name__ == "__main__":
    main()
