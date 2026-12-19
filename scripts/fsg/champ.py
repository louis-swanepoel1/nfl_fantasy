"""champ.py: the row universe and the champion's inputs in the feature store (design: reports/foundation_design.md,
3.2 and section 7, job 3).

    pw universe   the champion's rows exactly (in_champ = 1), plus Week 1 rows (in_champ = 0)
    group legacy  the champion's inputs under their own names, full precision (features_store's legacy flag)
    group unplayed  a_unplayed_before: the team's games this season before the row's week with no published stats

    python3 scripts/fsg/champ.py parity 2020-2026 [--out FILE]   T6 on the cache (numpy: the reference is the
                                                                   champion's own offline path)

How the champion's rows are made (the same path as the champion's offline evaluation, standard library):
    rows      the matrix's rows as the champion reads them: `data/training/rows_{s}.json.gz` (matrix.pack, i.e.
              matrix.week_rows output) for finished seasons, `.cache/matrix_rows_{current}_{w}.json`
              (matrix.cached_rows) for weeks 2..LAST_WEEK of the current season (calibrate.load_rows)
    fields    the champion's own fields (own_model.NEW_FIELDS and om_opp_x_imp) are removed and rebuilt by
              own_model.ensure_fields (own_model.FIELDS_VERSION) with a History from the cached nflverse files
              (as own_model_eval.history_from_cache: 2020 on, injury and roster news, the league's scoring from the
              cached league file, fs_facts.league_scoring, as the live History reads it from the league)
    live      `week_rows_live(U, s, w)` is matrix.week_rows + the same rebuild, for the live job (job 9)

The champion's rows enter the facts as the source `champ` (class pregame, one record per row, known in its own week,
utc = kickoff - 90 min): `attach(facts, seasons)`, called by the universe when the facts lack them. Each legacy feature
reads only its own row's record of its own week before kickoff, so T1/T2 hold for the group by construction; the
point-in-time correctness of the values is the champion's own.

Decisions (the simplest reading where the brief left a choice):
 1. in_champ = 1 rows are exactly calibrate.load_rows' rows (its CURRENT and LAST_WEEK are read from calibrate.py's
    source with ast, as calibrate imports numpy). Current-season weeks after LAST_WEEK are not in the universe until
    that constant moves (today 2026 Weeks 2-11; Weeks 12-13 are cached but not the champion's).
 2. Key pid: the gsis id (the row's own, else the DynastyProcess map of its sleeper_id, as the champion's gsis_of);
    a defense is DEF_<team>. A row with neither (7 kickers in 2025 with no Sleeper id) takes the gsis of the one
    player of that name on that team in the season's stats, else `noid:<name>:<team>`. Its values are still computed
    with no gsis, as the champion does. `week_rows_live` keys its rows with the same `Champion.keyed` (the live id
    map in place of the cache's), so live and history keys agree.
 3. Columns: per position, the champion's inputs (own_model.FEATURES) plus everything its number reads from the row:
    the fill chains (FALLBACK: vol, om_opp_x_imp, ...), snap_x_imp's and om_k_imp2's stand-ins (snap4, implied) and
    the QB-downgrade layer's qb_good_delta at RB/WR/TE. Each column is registered for the positions that use it.
    `vol` is not registered at QB (QB_NEVER): the matrix makes it for the skill group only (job 10).
    Values are the rows' raw values (None stays null): own_model.value() on the store's copies gives the champion's.
 4. Legacy `wind` and `cold` are the schedule's as-played weather in history (features.game_weather): the champion's
    own train/serve difference, stored as it is (parity), recorded under a pregame record by `features_store.Facts.add`
    directly (fs_facts' blocked-field guard is for the facts it loads). Flagged for the bake-off (with the other
    columns listed below the decisions).
 5. Week 1 rows (in_champ = 0): every team with a Week 1 game gets
      - its players at QB, RB, WR and TE (the champion's skill positions) on its Week 1 roster (fs_facts `rosters`,
        nflverse weekly rosters; rookies included), position and team as that roster gives them. "On the roster" is
        status ACT, INA, RES or EXE; CUT, DEV (practice squad) and RET are left out. The roster record is a
        `roster_prev` fact (a feature sees it only from Week 2), but membership is known before kickoff: cuts,
        practice-squad and reserve moves are made before the game, and ACT and INA (the game-day inactive list,
        the only game-day part) are taken together, so membership says nothing about inactives. No column is
        derived from it. The store has no roster fact dated before Week 1's kickoff with a team: `bio` is dated
        then but carries no team and includes cut and practice-squad players.
      - one kicker: the depth chart's (fs_facts `depth`, the chart dated before the team's kickoff) K entry with the
        lowest depth, ties to the lower gsis id (two named happens in 2-3 teams a season, always at depths 1 and 2).
        A chart that names none falls back to the roster's kicker at ACT or INA if there is exactly one, else no K
        row (2020-26: one team each in 2022, GB, and 2023, LAC, whose kicker the roster lists as a punter; GB gets
        its roster kicker, LAC none).
      - its defense.
    Reserve-list players stay in. No column exposes a Week 1 reserve-list status today: the row's own week's roster
    status is blocked by design and earlier weeks' rosters don't exist in Week 1; job 8 (availability) owns the
    status columns (its depth rank is null for a player off the chart, the nearest proxy). Legacy columns are null
    on these rows (the champion has no Week 1 number). Without roster facts only the kickers and defenses remain.
 6. a_unplayed_before counts the team's games this season in earlier weeks (the `schedule` facts) with no `team_stats`
    record visible to the row (0 in history; live, last week's games before nflverse publishes). Null with no
    schedule facts.
 7. The group hash also covers what the rows are made from (`use_config`, run at import for the default Config):
    FIELDS_VERSION, the source of matrix.py, own_model.py, news.py, status.py, sources.py and every scripts/ module
    they import (transitively), and a sha256 of every row file the champion reads (packed seasons and the current
    season's cached weeks up to LAST_WEEK). Each legacy feature's src_hash is folded with it, so a repack, a
    cached_rows rewrite or a matrix change rebuilds the parts. Limitation: features_store's hash is per group, not
    per (group, season), so one season's changed file rebuilds every season's legacy part (about a minute for
    2020-26). A per-season fix needs a hook in features_store (e.g. `describe_group(group, season_hash=fn)` with
    fn(season) folded into the part's freshness check). The cached nflverse files behind the History are covered by
    the facts stamps (`facts_through`), not here. A build over other row files calls `use_config(reg, cfg)`.

For Phase 3 (documented, not fixed: parity means storing the champion's values as they are):
  - Legacy columns whose history value is not what was known before kickoff (train/serve differences):
      wind, cold    as-played weather (games.csv); live reads a forecast
      dome          a retractable roof's actual state; live gets the schedule's default
      implied, spread, total, li, opp_implied   closing lines; live reads the line of the moment. Built on them:
                    snap_x_imp, opp_x_imp, om_opp_x_imp, om_xpts_imp_q, om_xpts_imp_cq, om_k_imp2 and the K/DEF
                    `model` column
      xfp, yac, broken, drops, rz, gl   last week's value is always present in history; live it may be a week
                    short (published late)
  - `Champion.history` is a second copy of own_model_eval.history_from_cache, guarded only by the manual parity
    run (`parity`); moving it to a shared module needs an edit outside this job.
  - 2026 stops at calibrate's LAST_WEEK (today 11): later cached weeks enter only when that constant moves.
Standard library only (the `parity` command imports the champion's numpy evaluator lazily, offline).
"""
from __future__ import annotations

import ast
import csv
import datetime as _dt
import gzip
import hashlib
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import blend_model as BM  # noqa: E402
import features_store as FS  # noqa: E402
import own_model as OM  # noqa: E402
import sources as SRC  # noqa: E402

ROOT = SCRIPTS.parent
SOURCE = "champ"
LEAD = _dt.timedelta(minutes=90)
W1_POS = ("QB", "RB", "WR", "TE")       # Week 1 rows from the roster (the kicker comes from the depth chart)
ON_ROSTER = ("ACT", "INA", "RES", "EXE")  # on the team (53-man roster, game-day inactive, reserve lists, exempt)
# own_model_eval.history_from_cache's columns (the champion's offline History)
HIST_KEEP = OM.HIST_COLS
STRIP = frozenset(OM.NEW_FIELDS) | {"om_opp_x_imp", OM.FIELDS_VERSION_ROW} | OM.RANK_FIELDS


# ---------------------------------------------------------------------------------------------- columns
QB_NEVER = frozenset({"vol"})   # fill-chain fields the matrix never makes on a QB row (decision 3)


def _needs(pos: str) -> list:
    out, todo = [], list(OM.rank_free(pos))   # never the expert ranks (NEEDS): the store bans them
    if pos in OM.QB_LAYER_POS:
        todo.append("qb_good_delta")
    if pos == "QB":
        todo += ["qb_start", "qb_own"]
    while todo:
        n = todo.pop(0)
        if n in out:
            continue
        out.append(n)
        # `vol` (the volume model) is made by matrix.week_rows for the skill group only, so on a QB row it is always
        # null: the QB fill chains (recent, xfp -> vol) read it and always find None. Not registered at QB (job 10).
        todo += [a for a in OM.FALLBACK.get(n, ()) if not (pos == "QB" and a in QB_NEVER)]
        if n == "snap_x_imp":
            todo += ["snap4", "implied"]
        if n == "om_k_imp2":
            todo.append("implied")
    return out


NEEDS = {p: _needs(p) for p in OM.POSITIONS}
# The blend's expected-starter quality inputs (blendfix round, reports/blendfix_round.md; owner, 6 Dec 2026: "misses
# things like lines, qb quality"). The champion computes qb_good (his quality index), om_qvol (his team-volume
# index) and om_newqb (a first start for the team) on every skill row but reads them at RB only; the blend's WR and
# TE members read them too, with two interactions made from the champion's own fields (qb_good x the conditional
# target share, qb_good x the expected targets). Not champion inputs: own_model.FEATURES and NEEDS are unchanged.
# The list per position is blend_model.INPUT_EXTRA (one place: the weekly job's checks read it too).
BLEND_EXTRA = BM.INPUT_EXTRA
DERIVED = {"qbq_x_tsh": ("qb_good", "om_tsh_c"), "qbq_x_xtgt": ("qb_good", "om_xtgt_cq")}   # a product of two fields
# A derived input of another group's field (blend_model.DERIVED_X: a report flag times the level) is not stored
# here: the matrix and the scorer compute it from its two fields.
STORED = {p: NEEDS[p] + [n for n in BLEND_EXTRA.get(p, ()) if n not in NEEDS[p] and n not in BM.DERIVED_X.get(p, {})]
          + [n for n in BM.FLAG_ONLY.get(p, ()) if n not in NEEDS[p]]      # flag-only (rain_mm): never a member column
          for p in OM.POSITIONS}
LEGACY = sorted({n for v in STORED.values() for n in v})
POS_OF = {n: frozenset(p for p in OM.POSITIONS if n in STORED[p]) for n in LEGACY}


def field(r: dict, n: str):
    """A stored field of a champion row: its own value, or a DERIVED product (None when a factor is missing)."""
    if n not in DERIVED:
        return r.get(n)
    a, b = (r.get(c) for c in DERIVED[n])
    if a is None or b is None:
        return None
    try:
        v = float(a) * float(b)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


# ---------------------------------------------------------------------------------------------- config
def _calibrate_consts(path: Path) -> dict:
    """CURRENT and LAST_WEEK from calibrate.py's source (it imports numpy, so it is read, not imported)."""
    out = {}
    for node in ast.parse(path.read_text()).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id in ("CURRENT", "LAST_WEEK"):
            out[node.targets[0].id] = ast.literal_eval(node.value)
    return out


class Config:
    """Where the champion's rows and history come from. Defaults: the repository's cache and packed rows."""

    def __init__(self, cache=None, packed=None, current=None, last_week=None, first=None, hist_seasons=None):
        import protocol as P
        c = _calibrate_consts(SCRIPTS / "calibrate.py")
        self.cache = Path(cache or SRC.CACHE)
        self.packed = Path(packed or ROOT / "data" / "training")
        self.current = int(current if current is not None else c.get("CURRENT", P.CURRENT))
        lw = c.get("LAST_WEEK", {}) if last_week is None else last_week
        self.last_week = {int(k): int(v) for k, v in (lw.items() if isinstance(lw, dict) else {self.current: lw}.items())}
        self.first = int(first if first is not None else P.FIRST_SEASON)
        self.hist_seasons = list(hist_seasons or range(self.first, P.CURRENT + 1))


# ---------------------------------------------------------------------------------------------- the champion's rows
class Champion:
    """The champion's rows at own_model.FIELDS_VERSION, one season at a time (History and maps built once)."""

    def __init__(self, cfg: Config | None = None):
        self.cfg = cfg or Config()
        self._hist = self._ids = self._games = self._rain = None
        self.names = defaultdict(set)   # (season, display name, team) -> gsis ids (a row without a gsis)
        self._named = set()             # seasons read into self.names

    # -- inputs, as the champion's offline path reads them
    def schedule(self) -> list:
        with (self.cfg.cache / "games.csv").open(newline="") as fh:
            return [g for g in csv.DictReader(fh) if g["game_type"] == "REG" and int(g["season"]) >= self.cfg.first]

    def history(self) -> "OM.History":
        if self._hist is None:
            import news
            cache = self.cfg.cache
            seasons, snaps = {}, {}
            for s in self.cfg.hist_seasons:
                p = cache / f"stats_player_week_{s}.csv"
                if p.exists():
                    with p.open(newline="") as fh:
                        seasons[s] = [{k: r.get(k, "") for k in HIST_KEEP} for r in csv.DictReader(fh)
                                      if r["position"] in SRC.PLAYER_POSITIONS]
                p = cache / f"snap_counts_{s}.csv"
                if p.exists():
                    with p.open(newline="") as fh:
                        snaps[s] = [{k: r.get(k) for k in ("player", "team", "week", "game_type", "offense_pct")}
                                    for r in csv.DictReader(fh) if SRC.snap_label_kept(r.get("position"))]
            h = OM.History(seasons, self.schedule(), OM.load_draft(cache / "db_playerids.csv"), snaps,
                           scoring=self.scoring())
            h.news = news.News.from_cache(cache, self.cfg.hist_seasons)
            self._hist = h
        return self._hist

    def scoring(self) -> dict:
        """The league's scoring_settings (the cached league file, fs_facts.league_scoring), as the live History's."""
        import fs_facts
        return fs_facts.league_scoring(self.cfg.cache)

    def name_ids(self, s: int, name, team) -> set:
        """gsis ids of the players called `name` on `team` in season s's stats (the cached file, the History's rows)."""
        if s not in self._named:
            self._named.add(s)
            p = self.cfg.cache / f"stats_player_week_{s}.csv"
            if p.exists():
                with p.open(newline="") as fh:
                    for r in csv.DictReader(fh):
                        if r["position"] in SRC.PLAYER_POSITIONS:
                            self.names[(s, r["player_display_name"], r["team"])].add(r["player_id"])
        return self.names.get((s, name, team), set())

    def ids(self) -> dict:
        """sleeper_id -> gsis (DynastyProcess), as the champion's gsis_of."""
        if self._ids is None:
            self._ids = {}
            with (self.cfg.cache / "db_playerids.csv").open(newline="") as fh:
                for r in csv.DictReader(fh):
                    if r["sleeper_id"] not in ("", "NA") and r["gsis_id"] not in ("", "NA"):
                        self._ids[r["sleeper_id"]] = r["gsis_id"]
        return self._ids

    def games(self) -> dict:
        """(season, week, team) -> {game_id, opp, home, kickoff_utc}."""
        if self._games is None:
            self._games = {}
            for g in self.schedule():
                if not g.get("gametime"):
                    continue
                ko = SRC.kickoff_utc(g).astimezone(_dt.timezone.utc)
                s, w = int(g["season"]), int(g["week"])
                for t, o, h in ((g["home_team"], g["away_team"], 1), (g["away_team"], g["home_team"], 0)):
                    self._games[(s, w, t)] = {"game_id": g["game_id"], "opp": o, "home": h, "ko": ko}
        return self._games

    def base_rows(self, s: int) -> list:
        """The matrix's rows for season s as the champion reads them (calibrate.load_rows)."""
        if s < self.cfg.current:
            p = self.cfg.packed / f"rows_{s}.json.gz"
            return json.loads(gzip.decompress(p.read_bytes())) if p.exists() else []
        rows = []
        for w in range(2, self.cfg.last_week.get(s, 18) + 1):
            p = self.cfg.cache / f"matrix_rows_{s}_{w:02d}.json"
            if p.exists():
                rows.extend(json.loads(p.read_text()))
        return rows

    def gsis_of(self, r: dict):
        return r.get("gsis") or self.ids().get(r.get("sleeper_id") or "")

    def rebuild(self, rows: list) -> list:
        """The champion's own fields removed and rebuilt (own_model.ensure_fields, every week)."""
        for r in rows:
            for k in STRIP & set(r):
                del r[k]
        weeks = {(r["season"], r["week"]) for r in rows}
        n = OM.ensure_fields(rows, self.history(), self.gsis_of)
        if n != len(weeks):
            raise RuntimeError(f"ensure_fields rebuilt {n} of {len(weeks)} weeks")
        return self.rain(rows)

    def rain(self, rows: list) -> list:
        """History rows of a flag-only position get the game's as-played rain (game_wx.rain_at: the committed
        history, else a build's archive fill; None where neither holds it), whatever the cached row says: the packed
        seasons carry no rain and a week cached before the archive held its games would keep a null."""
        flagged = {p for p, names in BM.FLAG_ONLY.items() if BM.RAIN_X_FLAG in names}
        if not flagged:
            return rows
        import game_wx as WX
        if self._rain is None:
            self._rain = {}
            for g in self.schedule():
                v = WX.rain_at(g)
                for t in (g.get("home_team"), g.get("away_team")):
                    self._rain[(int(g["season"]), int(g["week"]), t)] = v
        for r in rows:
            if r.get("pos") in flagged:
                r[BM.RAIN_X_FLAG] = self._rain.get((r["season"], r["week"], r["team"]))
        return rows

    def rows(self, s: int) -> list:
        """The champion's rows of season s at own_model.FIELDS_VERSION, with `pid`."""
        return self.keyed(self.rebuild(self.base_rows(s)))

    def keyed(self, rows: list, gsis_of=None) -> list:
        """Set `pid` (decision 2); the one key rule for history and live (`gsis_of` defaults to the cache's map)."""
        gsis_of = gsis_of or self.gsis_of
        for r in rows:
            if r.get("pos") == "DEF":
                r["pid"] = "DEF_" + r["team"]
                continue
            g = gsis_of(r)
            if not g:
                found = self.name_ids(r["season"], r.get("name"), r.get("team"))
                g = next(iter(found)) if len(found) == 1 else f"noid:{r.get('name')}:{r.get('team')}"
            r["pid"] = g
        seen = set()
        for r in rows:
            k = (r["season"], r["week"], r["pid"])
            if k in seen:
                raise ValueError(f"duplicate champion key {k}")
            seen.add(k)
        return rows

    def records(self, rows: list) -> tuple[list, list]:
        """(facts records, universe id rows) for keyed rows."""
        games = self.games()
        recs, ids = [], []
        for r in rows:
            s, w, t = r["season"], r["week"], r["team"]
            g = games[(s, w, t)]
            ko = g["ko"]
            rec = {"known": (s, w), "utc": ko - LEAD, "season": s, "week": w, "pid": r["pid"]}
            for n in STORED.get(r.get("pos"), ()):
                v = field(r, n)
                if v is not None:
                    rec[n] = v
            recs.append(rec)
            ids.append({"season": s, "week": w, "pid": r["pid"], "pos": r["pos"], "team": t, "opp": g["opp"],
                        "game_id": g["game_id"], "home": g["home"], "sleeper_id": r.get("sleeper_id"), "in_champ": 1,
                        "kickoff_utc": ko.strftime("%Y-%m-%dT%H:%M:%SZ")})
        return recs, ids


def week_rows_live(U, s: int, w: int, champ: Champion | None = None, **kw) -> list:
    """matrix.week_rows for (s, w) with the champion's fields rebuilt and `pid` set (for the live job)."""
    import matrix as M
    champ = champ or Champion()
    rows = M.week_rows(U, s, w, **kw)
    gs = lambda r: r.get("gsis") or U.id_map.get(r.get("sleeper_id") or "")  # noqa: E731
    for r in rows:
        for k in STRIP & set(r):
            del r[k]
    OM.ensure_fields(rows, OM.history_for(U), gs)
    return champ.keyed(rows, gs)


# ---------------------------------------------------------------------------------------------- facts and universe
def _champ(facts: FS.Facts, cfg: Config | None = None) -> Champion:
    c = facts.memo.get(("champ", "obj"))
    if c is None or (cfg is not None and c.cfg is not cfg):
        c = facts.memo[("champ", "obj")] = Champion(cfg)
    return c


def attach(facts: FS.Facts, seasons, cfg: Config | None = None, champ: Champion | None = None) -> dict:
    """Add the champion's rows of `seasons` to `facts` as the source `champ` (other seasons kept); their universe
    id rows go to facts.memo. Returns {season: rows}."""
    if champ is not None:
        facts.memo[("champ", "obj")] = champ
    c = champ or _champ(facts, cfg)
    seasons = sorted({int(s) for s in seasons})
    keep = [r for r in facts.rows(SOURCE) if r["season"] not in seasons]
    out = {}
    for s in seasons:
        recs, ids = c.records(c.rows(s))
        keep += recs
        facts.memo[("champ", "ids", s)] = ids
        out[s] = len(ids)
    facts.add(SOURCE, "pregame", keep, index=("pid",))
    return out


def _depth_key(d):
    v = d.get("depth")
    return (v if isinstance(v, (int, float)) else 99, d.get("pid") or "")


def week1_rows(facts: FS.Facts, season: int, champ: Champion) -> list:
    """Week 1 rows (in_champ = 0), decision 5: each team's Week 1 roster (rookies included) at QB/RB/WR/TE, its
    chart's kicker and its defense."""
    games = champ.games()
    teams = sorted({t for (s, w, t) in games if s == season and w == 1})
    roster = defaultdict(list)
    for r in facts.rows("rosters"):
        if r.get("season") == season and r.get("week") == 1 and r.get("pid") and r.get("roster_status") in ON_ROSTER:
            roster[r.get("team")].append(r)
    to_sl = {g: s for s, g in champ.ids().items()}
    def_sl = {r["team"]: r.get("sleeper_id") for r in facts.memo.get(("champ", "ids", season), ()) if r["pos"] == "DEF"}
    out, seen = [], set()
    for t in teams:
        g = games[(season, 1, t)]
        ko = g["ko"].strftime("%Y-%m-%dT%H:%M:%SZ")
        base = {"season": season, "week": 1, "team": t, "opp": g["opp"], "game_id": g["game_id"], "home": g["home"],
                "in_champ": 0, "kickoff_utc": ko}
        for r in sorted(roster.get(t, ()), key=lambda r: r["pid"]):
            p = r["pid"]
            if r.get("position") in W1_POS and p not in seen:
                seen.add(p)
                out.append(dict(base, pid=p, pos=r["position"], sleeper_id=to_sl.get(p)))
        chart = FS.AsOf(facts, season, 1, ko).this_week("depth", "team", t)
        ks = sorted((d for d in chart if d.get("slot") == "K" and d.get("pid") and d["pid"] not in seen), key=_depth_key)
        if not ks:   # no kicker on the chart: the roster's one kicker on the active roster, if exactly one
            ks = [r for r in roster.get(t, ()) if r.get("position") == "K" and r.get("roster_status") in ("ACT", "INA")
                  and r["pid"] not in seen]
            ks = ks if len(ks) == 1 else []
        if ks:
            seen.add(ks[0]["pid"])
            out.append(dict(base, pid=ks[0]["pid"], pos="K", sleeper_id=to_sl.get(ks[0]["pid"])))
        out.append(dict(base, pid="DEF_" + t, pos="DEF", sleeper_id=def_sl.get(t, t)))
    return out


@FS.universe("pw")
def pw_universe(facts, season):
    """The champion's rows (attached on first use) plus Week 1 rows."""
    season = int(season)
    ids = facts.memo.get(("champ", "ids", season))
    if ids is None:
        attach(facts, [season])
        ids = facts.memo[("champ", "ids", season)]
    return list(ids) + week1_rows(facts, season, _champ(facts))


# ---------------------------------------------------------------------------------------------- features
def _record(view, row):
    rs = view.this_week(SOURCE, "pid", row["pid"])
    return rs[-1] if rs else None


def _legacy_fn(names):
    def legacy(view, row):
        rec = _record(view, row)
        return {n: rec.get(n) for n in names} if rec else {}
    return legacy


_BY_POS = defaultdict(list)
for _n in LEGACY:
    _BY_POS[POS_OF[_n]].append(_n)
for _ps, _names in sorted(_BY_POS.items(), key=lambda kv: sorted(kv[0])):
    FS.feature("legacy", _names, positions=sorted(_ps), sources=[SOURCE], classes=["pregame"], legacy=True)(
        _legacy_fn(_names))


# The modules the champion's rows depend on: the matrix (which makes the rows) and the champion's own field code,
# with every scripts/ module they import, transitively (conservative: a change anywhere in that closure rebuilds).
CODE_ROOTS = ("matrix", "own_model", "news", "status", "sources")
_IMPORT_RE = re.compile(r"^\s*(?:from\s+([A-Za-z_]\w*)[\w.]*\s+import|import\s+([A-Za-z_][\w., ]*))", re.M)


def code_files(roots=CODE_ROOTS) -> list:
    """The scripts/ modules reachable from `roots` by import (a regex over each file: fast, and a false positive only
    adds a file to the hash)."""
    todo, seen = list(roots), {}
    while todo:
        n = todo.pop()
        p = SCRIPTS / f"{n}.py"
        if n in seen or not p.exists():
            continue
        seen[n] = p
        for a, b in _IMPORT_RE.findall(p.read_text()):
            todo += [a] if a else [x.strip().split()[0].split(".")[0] for x in b.split(",") if x.strip()]
    return [seen[k] for k in sorted(seen)]


def _code_hash() -> str:
    h = hashlib.sha256(f"FIELDS_VERSION={OM.FIELDS_VERSION}".encode())
    for p in code_files():
        h.update(p.name.encode() + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()


def row_files(cfg: Config) -> list:
    """Every file Champion.base_rows reads, for every season from cfg.first to cfg.current."""
    out = []
    for s in range(cfg.first, cfg.current + 1):
        if s < cfg.current:
            out.append(cfg.packed / f"rows_{s}.json.gz")
        else:
            out += [cfg.cache / f"matrix_rows_{s}_{w:02d}.json" for w in range(2, cfg.last_week.get(s, 18) + 1)]
    return out


def data_hash(cfg: Config) -> str:
    """sha256 of the row files (name and content; a missing file hashes as missing). Per group, not per season:
    features_store's freshness check has no per-season hook, so a change to one season's file rebuilds every season's
    legacy part (decision 7)."""
    h = hashlib.sha256()
    for p in row_files(cfg):
        h.update(p.name.encode() + b"\0")
        h.update(hashlib.sha256(p.read_bytes()).digest() if p.exists() else b"<missing>")
    return h.hexdigest()


def scoring_hash(cfg: Config) -> str:
    """sha256 of the league's scoring the History reads (the cached league file's scoring_settings; "<missing>"
    without one: nothing is fetched here, at import)."""
    try:
        league_id = json.loads((ROOT / "config.json").read_text())["league_id"]
        sc = json.loads((cfg.cache / f"sleeper_league_{league_id}.json").read_text())["scoring_settings"]
    except (OSError, ValueError, KeyError):
        return "<missing>"
    return hashlib.sha256(json.dumps(sc, sort_keys=True).encode()).hexdigest()


def use_config(reg: "FS.Registry", cfg: Config | None = None) -> str:
    """Fold the champion's code and `cfg`'s row files into every legacy feature's src_hash in `reg` (idempotent: the
    feature's own hash is kept on its function). Done at import for the default Config; a build over other row files
    (tests, a fixture) calls it with that Config. Returns the folded suffix."""
    cfg = cfg or Config()
    fold = _code_hash() + data_hash(cfg) + scoring_hash(cfg)
    for f in reg.by("legacy"):
        if not hasattr(f.fn, "_fs_base"):
            f.fn._fs_base = f.src_hash
        f.src_hash = hashlib.sha256((f.fn._fs_base + fold).encode()).hexdigest()[:16]
    return fold


use_config(FS.REGISTRY)


@FS.feature("unplayed", ["a_unplayed_before"], sources=["schedule", "team_stats"], classes=["pregame", "game"])
def unplayed_before(view, row):
    key = ("unplayed", view.season, view.week, view.kickoff)
    m = view.memo.get(key)
    if m is None:
        if view.records("schedule"):
            sched = [g for g in view.records("schedule") if g.get("season") == view.season and g.get("week", 99) < view.week]
            m = defaultdict(int)
            for g in sched:
                for t in (g.get("home"), g.get("away")):
                    if not any(x.get("season") == view.season and x.get("week") == g["week"] for x in view.team_games(t)):
                        m[t] += 1
            m = dict(m)
        else:
            m = None
        view.memo[key] = m = (m,)
    if m[0] is None:
        return {}
    return {"a_unplayed_before": m[0].get(row["team"], 0)}


# ---------------------------------------------------------------------------------------------- T6 on the cache
def _eq(a, b, tol=1e-9) -> float:
    """0.0 when equal (both null, or within tol); else the absolute difference (inf for null vs a number)."""
    if a is None and b is None:
        return 0.0
    if a is None or b is None:
        return float("inf")
    return abs(float(a) - float(b))


def compare(ids: dict, cols: dict, ref: list) -> dict:
    """The store's legacy columns (read back) against the champion's rows: key sets and the largest difference."""
    n = len(ids.get("pid", []))
    store = {}
    for i in range(n):
        if ids["in_champ"][i] == 1:
            store[(ids["season"][i], ids["week"][i], ids["pid"][i])] = i
    refk = {(r["season"], r["week"], r["pid"]): r for r in ref}
    out = {"rows": len(refk), "store_rows": len(store), "keys_equal": set(store) == set(refk),
           "missing": len(set(refk) - set(store)), "extra": len(set(store) - set(refk)), "max_abs": 0.0,
           "worst": None, "cells": 0, "week1": sum(1 for x in ids.get("in_champ", []) if x == 0)}
    for k, r in refk.items():
        i = store.get(k)
        if i is None:
            continue
        for c in NEEDS.get(r["pos"], ()):
            d = _eq(cols[c][i], r.get(c))
            out["cells"] += 1
            if d > out["max_abs"]:
                out["max_abs"], out["worst"] = d, [list(k), c, cols[c][i], r.get(c)]
    return out


def parity(seasons, out_path, root=None, log=print) -> dict:
    """T6 per season: the store's legacy columns (built and read back through features_store) against the champion's
    rows rebuilt by its own offline path (calibrate.load_rows + own_model_eval.history_from_cache + add_fields).
    Results are appended to `out_path` (JSON lines) as each season finishes; finished seasons are skipped."""
    import tempfile
    import time
    out_path = Path(out_path)
    done = {}
    if out_path.exists():
        for line in out_path.read_text().splitlines():
            d = json.loads(line)
            done[d["season"]] = d
    todo = [s for s in seasons if s not in done]
    if not todo:
        return done
    import calibrate as C   # numpy: the champion's own offline path (offline only)
    import own_model_eval as E
    t = time.time()
    ref_all = C.load_rows()
    ref_hist = E.history_from_cache()
    ref_ids = E.sleeper_to_gsis()
    log(f"reference loaded ({time.time() - t:.0f}s)")
    champ = Champion()
    reg = FS.fresh_registry(Path(__file__).resolve().parent)
    for s in todo:
        t = time.time()
        ref = [r for r in ref_all if r["season"] == s]
        by_w = defaultdict(list)
        for r in ref:
            by_w[r["week"]].append(r)
        for w in sorted(by_w):
            OM.add_fields(by_w[w], ref_hist, lambda r: r.get("gsis") or ref_ids.get(r.get("sleeper_id") or ""))
        champ.keyed(ref)
        t_ref = time.time() - t
        facts = FS.Facts(stamps={s: "parity"}, loader_version="parity")
        with tempfile.TemporaryDirectory(dir=root) as d:
            t0 = time.time()
            attach(facts, [s], champ=champ)
            FS.build(facts, [s], groups=["legacy"], registry=reg, root=d)
            ids, cols = FS.read_table("pw", s, cols=LEGACY, root=d)
            res = compare(ids, cols, ref)
            res.update(season=s, seconds_store=round(time.time() - t0, 1), seconds_ref=round(t_ref, 1))
        done[s] = res
        with out_path.open("a") as fh:
            fh.write(json.dumps(res) + "\n")
        log(json.dumps(res))
        del ref, by_w, facts
        ref_all = [r for r in ref_all if r["season"] != s]
    return done


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["parity", "columns"])
    ap.add_argument("seasons", nargs="?", default="2020-2026")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "columns":
        for p in OM.POSITIONS:
            print(p, len(NEEDS[p]), " ".join(NEEDS[p]))
        print("legacy columns:", len(LEGACY))
        return
    lo, _, hi = a.seasons.partition("-")
    seasons = list(range(int(lo), int(hi or lo) + 1))
    import tempfile
    parity(seasons, a.out or (Path(tempfile.gettempdir()) / "fs_champ_parity.jsonl"))


if __name__ == "__main__":
    main()
