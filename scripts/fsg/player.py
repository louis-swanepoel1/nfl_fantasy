"""fsg/player.py: the player group of the feature store (design: reports/foundation_design.md, 1.1, 1.3, 1.5, 3.3;
Phase 2 job 4).

Every column is a pure function of the facts a row's `AsOf` view can see. The group reads the sources
player_stats (S1), snaps (S3), usage_ep (S10), pfr_pass/pfr_rush/pfr_rec (S11), ngs_pass/ngs_rush/ngs_rec (S12),
bio (S7), draft and combine (S16). Columns are generated from tables (`MEANS`, `RATES`, `WINDOWS`), not written
one by one.

Columns (pw, entity `p`; windows of 3.3: l1 l2 l4 l8 = his last n games played, s = this season to date,
ps = last season (all of it), c = career (facts from 2019), h2 h4 = exponentially weighted, half-life in games):
  p_<field>_<w>                 per-game mean of an S1 stat over the window (`MEANS`, S1 fields keep their names)
  p_snap_ / p_ep_ / p_pfr_ / p_ngs_pass_ / p_ngs_rush_ / p_ngs_rec_<field>_<w>    the same for the other sources
  p_<src>_<w>_n                 games in the window with a record of that source (src: games = S1, snap, ep,
                                pfr_pass, pfr_rush, pfr_rec, ngs_pass, ngs_rush, ngs_rec); l*, s, ps, c only
  p_<field>_<w>_n               for S1 fields that can be blank in a played game (EPA, CPOE, PACR, RACR)
  p_<rate>_<w>, _n, _shr        a rate as a ratio of sums over the window (`RATES`), the denominator behind it,
                                and the rate shrunk toward last season's league rate at his position
  p_gwt, p_gwt_s                games with the row's team (career, this season)
  p_gwq, p_tgt_wq               games with the team's expected QB, and his targets a game in them (RB WR TE)
  p_age, p_ht, p_wt, p_cmb_*, p_draft_*, p_undrafted, p_exp, p_rookie     the profile, as of the row
  p_lvl_*, p_form_*             the tested-and-dropped level and form variants (1.3), by own_model's functions

Decisions (where the job left a choice; the simplest reading):
 1. A game he played = an S1 (player_stats) record, as `own_model.History`. The other sources are aligned to those
    games by game_id; a played game with no record of a source counts toward neither that source's means nor its
    `_n`. A record of another source for a game with no S1 record is not read.
 2. A blank field is unknown (left out of its mean); the means' `_n` is the source's count of games, except for the
    S1 fields that are blank in played games (`NULLABLE`), which carry their own `_n`.
 3. l1-l8 cross seasons (the last n games he played); `ps` is last season whole; h2/h4 decay over every game he
    played (no extra decay at a season break) and carry no `_n` for means (the `c` count is the same games).
 4. Rates are ratios of sums of games where numerator and denominator are both known. `_n` is the denominator's
    sum (weighted at h2/h4). `_shr` = (num + K x prior) / (den + K): K is the champion's constant where it has one
    (PPC 20 carries, PPT 15 targets, broken tackles / contact yards 60 carries, points per opportunity 20), else
    about one game's worth of the denominator; the prior is the league's rate at his position over all of last
    season (point-in-time: every row of season s sees season s-1 whole). No last season in the facts: `_shr` null.
 5. A rookie (no games): every window value is null and every `_n` is 0; `_shr` is the prior.
 6. Points in the level and form variants are nflverse's `fantasy_points_ppr` (as `own_model.History`); the
    variants call `own_model.level_fields`, `_ew` and `kalman` with its constants: p_lvl_pl/car/o16/ppo/rel/
    pl_rel/top/hiue, p_lvl_shr (K 3, the champion's om_shr), p_lvl_shr_k1 and p_lvl_shr_k0 (weaker shrinkage),
    p_form_ewp/ewt/ewc 1-4, dev2, odev2, hot, kal002/kal005/kal015/kal_ad, kalo, kalo_ad. Calibration tiers
    are not features and are not stored.
 7. The team's expected QB (for p_gwq) = the player with the most pass attempts for that team in the team's
    latest game the view can see. A QB change announced this week is not known here (the availability group's).
 8. Profile: the latest bio record as of the row (birth date, height, weight, rookie and entry year, draft number),
    falling back to the combine (height, weight) and the draft (age at the draft). Age is at the row's kickoff.
    p_exp = season - rookie year (else entry year, else draft year); p_undrafted = 1 when bio or draft says he
    has a record but no pick. Text fields (college, position detail) are not stored.
 9. Only offensive and return stats are windowed (QB RB WR TE rows); defensive, kicking and punting S1 columns
    belong to the K/DEF phase.
10. Speed: one state per player in `view.memo`, extended game by game with the games the view can see (never a
    later one): per-season and career sums, exponentially weighted sums, the last 8 games and the last 40 for the
    level variants. It is rebuilt from the view's records when it can't be extended: fewer visible games than it
    holds (rows out of order), or a record of another source newly visible for a game already in it (a lagged
    source such as PFR published after the game's S1 line). Every column of a row is computed once (`_row`) and
    each registered function returns its slice.
Standard library only."""
from __future__ import annotations

import datetime as _dt
import sys
from pathlib import Path

_SCRIPTS = str(Path(__file__).resolve().parent.parent)
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)
import features_store as FS  # noqa: E402
import own_model as OM  # noqa: E402

GROUP = "player"
QB, ALL, REC = ("QB",), ("QB", "RB", "WR", "TE"), ("RB", "WR", "TE")
W_GAMES = ("l1", "l2", "l4", "l8", "s", "ps", "c")
W_HALF = (("h2", 2.0), ("h4", 4.0))
WINDOWS = W_GAMES + tuple(w for w, _ in W_HALF)
LAST = (("l1", 1), ("l2", 2), ("l4", 4), ("l8", 8))

# tag: (facts source, column prefix, count name, class)
SRC = {"st": ("player_stats", "", "games", "game"), "sn": ("snaps", "snap_", "snap", "game"),
       "ep": ("usage_ep", "ep_", "ep", "game"), "pp": ("pfr_pass", "pfr_", "pfr_pass", "lag1"),
       "pr": ("pfr_rush", "pfr_", "pfr_rush", "lag1"), "pc": ("pfr_rec", "pfr_", "pfr_rec", "lag1"),
       "np": ("ngs_pass", "ngs_pass_", "ngs_pass", "game"), "nr": ("ngs_rush", "ngs_rush_", "ngs_rush", "game"),
       "nc": ("ngs_rec", "ngs_rec_", "ngs_rec", "game")}
TAGS = tuple(SRC)
OTHER = TAGS[1:]

_PASS = ("completions attempts passing_yards passing_tds passing_interceptions sacks_suffered sack_yards_lost "
         "sack_fumbles_lost passing_air_yards passing_yards_after_catch passing_first_downs passing_epa passing_cpoe "
         "passing_2pt_conversions pacr passing_10 passing_16 passing_20 passing_40")
_RUSH = ("carries rushing_yards rushing_tds rushing_fumbles_lost rushing_first_downs rushing_epa "
         "rushing_2pt_conversions rushing_10 rushing_12 rushing_20 rushing_40")
_RECV = ("targets receptions receiving_yards receiving_tds receiving_fumbles_lost receiving_air_yards "
         "receiving_yards_after_catch receiving_first_downs receiving_epa receiving_2pt_conversions receiving_10 "
         "receiving_16 receiving_20 receiving_40 racr target_share air_yards_share wopr")
_MISC = ("fantasy_points_ppr fantasy_points fumbles_lost_total special_teams_tds punt_returns punt_return_yards "
         "kickoff_returns kickoff_return_yards")
# (tag, positions, fields): a per-game mean at every window
MEANS = (
    ("st", QB, _PASS), ("st", ALL, _RUSH), ("st", REC, _RECV), ("st", ALL, _MISC),
    ("sn", ALL, "offense_snaps offense_pct st_snaps st_pct"),
    ("ep", QB, "pass_attempt pass_air_yards pass_completions_exp pass_yards_gained_exp pass_touchdown_exp "
               "pass_first_down_exp pass_interception_exp pass_fantasy_points_exp pass_fantasy_points_diff"),
    ("ep", REC, "rec_attempt rec_air_yards receptions_exp rec_yards_gained_exp rec_touchdown_exp rec_first_down_exp "
                "rec_interception_exp rec_fantasy_points_exp rec_fantasy_points_diff"),
    ("ep", ALL, "rush_attempt rush_yards_gained_exp rush_touchdown_exp rush_first_down_exp rush_fantasy_points_exp "
                "rush_fantasy_points_diff total_yards_gained_exp total_touchdown_exp total_first_down_exp "
                "total_fantasy_points_exp total_fantasy_points_diff"),
    ("pp", QB, "passing_drops passing_drop_pct passing_bad_throws passing_bad_throw_pct times_sacked times_blitzed "
               "times_hurried times_hit times_pressured times_pressured_pct"),
    ("pr", ALL, "rushing_yards_before_contact rushing_yards_before_contact_avg rushing_yards_after_contact "
                "rushing_yards_after_contact_avg rushing_broken_tackles"),
    ("pc", REC, "receiving_broken_tackles receiving_drop receiving_drop_pct receiving_int receiving_rat"),
    ("np", QB, "avg_time_to_throw avg_completed_air_yards avg_intended_air_yards avg_air_yards_differential "
               "aggressiveness max_completed_air_distance avg_air_yards_to_sticks passer_rating completion_percentage "
               "expected_completion_percentage completion_percentage_above_expectation avg_air_distance "
               "max_air_distance"),
    ("nr", ALL, "efficiency percent_attempts_gte_eight_defenders avg_time_to_los avg_rush_yards expected_rush_yards "
                "rush_yards_over_expected rush_yards_over_expected_per_att rush_pct_over_expected"),
    ("nc", REC, "avg_cushion avg_separation avg_intended_air_yards percent_share_of_intended_air_yards "
                "catch_percentage avg_yac avg_expected_yac avg_yac_above_expectation"),
)
NULLABLE = frozenset({"passing_epa", "passing_cpoe", "pacr", "rushing_epa", "receiving_epa", "racr"})


def _num(r, k):
    v = r.get(k)
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _lin(*terms):
    """A derived per-game field: sum of coefficient x field; None if any field is unknown."""
    def f(r):
        tot = 0.0
        for c, k in terms:
            v = _num(r, k)
            if v is None:
                return None
            tot += c * v
        return tot
    return f


def _team_snaps(r):
    s, p = _num(r, "offense_snaps"), _num(r, "offense_pct")
    return s / p if s is not None and p else None


# derived per-game fields: (tag, name) -> fn(record)
DERIVED = {
    ("st", "_recpts"): _lin((1, "receptions"), (0.1, "receiving_yards"), (6, "receiving_tds")),
    ("st", "_rushpts"): _lin((0.1, "rushing_yards"), (6, "rushing_tds")),
    ("st", "_opp"): _lin((1, "targets"), (1, "carries")),
    ("st", "_dropbacks"): _lin((1, "attempts"), (1, "sacks_suffered")),
    ("sn", "_team_off"): _team_snaps,
}
# (name, positions, numerator (tag, field), denominator (tag, field), K)
RATES = (
    ("catch_rate", REC, ("st", "receptions"), ("st", "targets"), 15),
    ("yds_per_tgt", REC, ("st", "receiving_yards"), ("st", "targets"), 15),
    ("yds_per_rec", REC, ("st", "receiving_yards"), ("st", "receptions"), 10),
    ("adot", REC, ("st", "receiving_air_yards"), ("st", "targets"), 15),
    ("yac_per_rec", REC, ("st", "receiving_yards_after_catch"), ("st", "receptions"), 10),
    ("rec_td_rate", REC, ("st", "receiving_tds"), ("st", "targets"), 30),
    ("rec_pts_per_tgt", REC, ("st", "_recpts"), ("st", "targets"), 15),
    ("tgt_per_snap", REC, ("st", "targets"), ("sn", "offense_snaps"), 50),
    ("drop_rate", REC, ("pc", "receiving_drop"), ("st", "targets"), 30),
    ("ep_tgt_share", REC, ("ep", "rec_attempt"), ("ep", "rec_attempt_team"), 35),
    ("ep_rec_eff", REC, ("ep", "rec_fantasy_points"), ("ep", "rec_fantasy_points_exp"), 20),
    ("yds_per_car", ALL, ("st", "rushing_yards"), ("st", "carries"), 20),
    ("rush_td_rate", ALL, ("st", "rushing_tds"), ("st", "carries"), 30),
    ("rush_pts_per_car", ALL, ("st", "_rushpts"), ("st", "carries"), 20),
    ("pts_per_opp", ALL, ("st", "fantasy_points_ppr"), ("st", "_opp"), 20),
    ("opp_per_snap", ALL, ("st", "_opp"), ("sn", "offense_snaps"), 50),
    ("pts_per_snap", ALL, ("st", "fantasy_points_ppr"), ("sn", "offense_snaps"), 50),
    ("snap_share", ALL, ("sn", "offense_snaps"), ("sn", "_team_off"), 65),
    ("ybc_per_car", ALL, ("pr", "rushing_yards_before_contact"), ("pr", "carries"), 60),
    ("yaco_per_car", ALL, ("pr", "rushing_yards_after_contact"), ("pr", "carries"), 60),
    ("brk_per_car", ALL, ("pr", "rushing_broken_tackles"), ("pr", "carries"), 60),
    ("ep_car_share", ALL, ("ep", "rush_attempt"), ("ep", "rush_attempt_team"), 25),
    ("ep_xfp_share", ALL, ("ep", "total_fantasy_points_exp"), ("ep", "total_fantasy_points_exp_team"), 40),
    ("ep_eff", ALL, ("ep", "total_fantasy_points"), ("ep", "total_fantasy_points_exp"), 20),
    ("comp_pct", QB, ("st", "completions"), ("st", "attempts"), 50),
    ("yds_per_att", QB, ("st", "passing_yards"), ("st", "attempts"), 50),
    ("pass_td_rate", QB, ("st", "passing_tds"), ("st", "attempts"), 100),
    ("int_rate", QB, ("st", "passing_interceptions"), ("st", "attempts"), 100),
    ("sack_rate", QB, ("st", "sacks_suffered"), ("st", "_dropbacks"), 50),
    ("air_per_att", QB, ("st", "passing_air_yards"), ("st", "attempts"), 50),
    ("pressure_rate", QB, ("pp", "times_pressured"), ("st", "_dropbacks"), 50),
    ("bad_throw_rate", QB, ("pp", "passing_bad_throws"), ("st", "attempts"), 50),
    ("ep_pass_eff", QB, ("ep", "pass_fantasy_points"), ("ep", "pass_fantasy_points_exp"), 20),
)

# ---------------------------------------------------------------------------------------------- the field table
_MEAN_SPEC = [(tag, pos, f) for tag, pos, fields in MEANS for f in fields.split()]
FIELDS: list = []          # (tag, field): every per-game value the state keeps
_FI: dict = {}


def _field(tf):
    if tf not in _FI:
        _FI[tf] = len(FIELDS)
        FIELDS.append(tf)
    return _FI[tf]


MEAN_IX = [(_field((tag, f)), "p_" + SRC[tag][1] + f, pos, f in NULLABLE and tag == "st") for tag, pos, f in _MEAN_SPEC]
RATE_IX = [(name, pos, _field(num), _field(den), k) for name, pos, num, den, k in RATES]
NF, NR, NT = len(FIELDS), len(RATES), len(TAGS)
_BY_TAG = {t: [(i, f) for i, (tg, f) in enumerate(FIELDS) if tg == t] for t in TAGS}
_DECAY = [(w, 0.5 ** (1.0 / hl)) for w, hl in W_HALF]


def _names_for(positions_pred):
    """Column names of the means, rates and source counts applicable to a position set."""
    out = []
    for _i, base, pos, own_n in MEAN_IX:
        if positions_pred(pos):
            out += [f"{base}_{w}" for w in WINDOWS]
            if own_n:
                out += [f"{base}_{w}_n" for w in W_GAMES]
    for name, pos, *_ in RATE_IX:
        if positions_pred(pos):
            out += [f"p_{name}_{w}{x}" for w in WINDOWS for x in ("", "_n", "_shr")]
    return out


def _vec(rec, others):
    """One played game: (field values, rate (num, den) pairs, source presence)."""
    v = [None] * NF
    recs = {"st": rec}
    recs.update(others)
    for t in TAGS:
        r = recs.get(t)
        if r is None:
            continue
        for i, f in _BY_TAG[t]:
            fn = DERIVED.get((t, f))
            v[i] = fn(r) if fn else _num(r, f)
    rc = [None] * NR
    for j, (_n, _p, a, b, _k) in enumerate(RATE_IX):
        x, y = v[a], v[b]
        if x is not None and y is not None:
            rc[j] = (x, y)
    return v, rc, tuple(recs.get(t) is not None for t in TAGS)


class _Acc:
    """Sums over a set of games: field sums and counts, rate numerators and denominators, source counts."""
    __slots__ = ("S", "C", "RN", "RD", "T", "g")

    def __init__(self):
        self.S, self.C = [0.0] * NF, [0] * NF
        self.RN, self.RD = [0.0] * NR, [0.0] * NR
        self.T, self.g = [0] * NT, 0

    def add(self, v, rc, pres):
        S, C = self.S, self.C
        for i, x in enumerate(v):
            if x is not None:
                S[i] += x
                C[i] += 1
        for j, p in enumerate(rc):
            if p is not None:
                self.RN[j] += p[0]
                self.RD[j] += p[1]
        for k, b in enumerate(pres):
            if b:
                self.T[k] += 1
        self.g += 1


class _EW:
    """Exponentially weighted sums (the latest game weighs 1, a game n back d^n)."""
    __slots__ = ("d", "E", "W", "EN", "ED")

    def __init__(self, d):
        self.d = d
        self.E, self.W = [0.0] * NF, [0.0] * NF
        self.EN, self.ED = [0.0] * NR, [0.0] * NR

    def add(self, v, rc):
        d, E, W = self.d, self.E, self.W
        for i, x in enumerate(v):
            E[i] *= d
            W[i] *= d
            if x is not None:
                E[i] += x
                W[i] += 1.0
        EN, ED = self.EN, self.ED
        for j, p in enumerate(rc):
            EN[j] *= d
            ED[j] *= d
            if p is not None:
                EN[j] += p[0]
                ED[j] += p[1]


class _State:
    __slots__ = ("n", "last", "career", "seasons", "ew", "recent", "past40", "teams", "qbs", "gids", "seen")

    def __init__(self):
        self.n, self.last = 0, None
        self.career, self.seasons = _Acc(), {}
        self.ew = [_EW(d) for _w, d in _DECAY]
        self.recent = []      # last 8 (v, rc, pres)
        self.past40 = []      # last 40 ((season, week), own_model game dict)
        self.teams = {}       # (team, season) -> games
        self.qbs = {}         # (team, qb pid) -> [games, targets]
        self.gids, self.seen = set(), {}   # games in it; records of each other source read so far


def _game_qb(view, rec):
    """The pid with the most pass attempts for rec's team in rec's game (the game is visible: its records are)."""
    key = ("fsg_player", "gqb", rec.get("game_id"), rec.get("team"))
    memo = view.memo
    if key in memo:
        return memo[key]
    best, att = None, 0
    for r in view.records("player_stats", "game_id", rec.get("game_id")):
        a = _num(r, "attempts") or 0
        if r.get("team") == rec.get("team") and a > att:
            best, att = r.get("pid"), a
    memo[key] = best
    return best


def _extend(view, st, new, lists):
    if not new:
        return
    look = {t: {r.get("game_id"): r for r in lists[t]} for t in OTHER}
    for rec in new:
        gid = rec.get("game_id")
        others = {t: look[t][gid] for t in OTHER if gid in look[t]}
        v, rc, pres = _vec(rec, others)
        s = int(rec["season"])
        st.career.add(v, rc, pres)
        acc = st.seasons.get(s)
        if acc is None:
            acc = st.seasons[s] = _Acc()
        acc.add(v, rc, pres)
        for e in st.ew:
            e.add(v, rc)
        st.recent.append((v, rc, pres))
        if len(st.recent) > 8:
            st.recent.pop(0)
        st.past40.append(((s, int(rec["week"])), OM._game(rec)))
        if len(st.past40) > 40:
            st.past40.pop(0)
        team = rec.get("team")
        st.teams[(team, s)] = st.teams.get((team, s), 0) + 1
        q = st.qbs.setdefault((team, _game_qb(view, rec)), [0, 0.0])
        q[0] += 1
        q[1] += _num(rec, "targets") or 0.0
        st.gids.add(gid)
        st.n += 1
        st.last = rec


def _stale(st, games, lists) -> bool:
    """The state can't be extended to these visible records: fewer games than it holds (out of order), a different
    game history, or a newly visible record of another source for a game already in it (a lagged source)."""
    n = len(games)
    if n < st.n or (st.n and games[st.n - 1] is not st.last):
        return True
    for t in OTHER:
        k, lst = st.seen.get(t, 0), lists[t]
        if len(lst) < k or any(r.get("game_id") in st.gids for r in lst[k:]):
            return True
    return False


def _state(view, pid):
    """His state over exactly the S1 games the view can see (extended, or rebuilt when it can't be)."""
    games = view.player_games(pid)
    lists = {t: view.player_games(pid, SRC[t][0]) for t in OTHER}
    memo = view.memo.setdefault(("fsg_player", "state"), {})
    st = memo.get(pid)
    if st is None or _stale(st, games, lists):
        st = memo[pid] = _State()
    _extend(view, st, games[st.n:], lists)
    st.seen = {t: len(lists[t]) for t in OTHER}
    return st


def _prior(view, season):
    """{pos: [league rate or None per RATE]} over season - 1, every game the league played (all visible)."""
    key = ("fsg_player", "prior", season)
    memo = view.memo
    if key in memo:
        return memo[key]
    prev = season - 1
    look = {t: {} for t in OTHER}
    for t in OTHER:
        for r in view.records(SRC[t][0]):
            if r.get("season") == prev and r.get("pid") is not None:
                look[t][(r["pid"], r.get("game_id"))] = r
    acc = {}
    for r in view.records("player_stats"):
        if r.get("season") != prev:
            continue
        k = (r.get("pid"), r.get("game_id"))
        others = {t: look[t][k] for t in OTHER if k in look[t]}
        _v, rc, _p = _vec(r, others)
        a = acc.setdefault(r.get("position"), ([0.0] * NR, [0.0] * NR))
        for j, p in enumerate(rc):
            if p is not None:
                a[0][j] += p[0]
                a[1][j] += p[1]
    out = {pos: [(n / d if d > 0 else None) for n, d in zip(*a)] for pos, a in acc.items()}
    memo[key] = out
    return out


def _windows(st, season):
    """[(w, acc-like sums)] for the game windows: (S, C, RN, RD, T) tuples."""
    out = {}
    S, C, RN, RD, T = [0.0] * NF, [0] * NF, [0.0] * NR, [0.0] * NR, [0] * NT
    rec = st.recent
    marks = dict((k, w) for w, k in LAST)
    for back in range(1, 9):
        if back <= len(rec):
            v, rc, pres = rec[-back]
            for i, x in enumerate(v):
                if x is not None:
                    S[i] += x
                    C[i] += 1
            for j, p in enumerate(rc):
                if p is not None:
                    RN[j] += p[0]
                    RD[j] += p[1]
            for k, b in enumerate(pres):
                if b:
                    T[k] += 1
        if back in marks:
            out[marks[back]] = (list(S), list(C), list(RN), list(RD), list(T))
    empty = _Acc()
    for w, acc in (("s", st.seasons.get(season, empty)), ("ps", st.seasons.get(season - 1, empty)),
                   ("c", st.career)):
        out[w] = (acc.S, acc.C, acc.RN, acc.RD, acc.T)
    return out


def _level_form(st, season, pos) -> dict:
    past = st.past40
    prior = OM.PRIOR_PPG.get(pos, 4.0)
    cur = [g for (s, _), g in past if s == season]
    prev = [g for (s, _), g in past if s == season - 1]
    sc, sp = sum(g["pts"] for g in cur), sum(g["pts"] for g in prev)
    ne = len(cur) + OM.PREV_W * len(prev)
    out = {}
    for name, k in (("p_lvl_shr", OM.SHRINK_K), ("p_lvl_shr_k1", 1.0), ("p_lvl_shr_k0", 0.0)):
        out[name] = (sc + OM.PREV_W * sp + k * prior) / (ne + k) if ne + k > 0 else None
    shr = out["p_lvl_shr"]
    r16 = past[-16:]
    wts = [1.0 if s == season else OM.PREV_W for (s, _), _g in r16]
    for hl in OM.FORM_HL:
        out[f"p_form_ewp{hl}"] = OM._ew([g["pts"] for _, g in r16], hl, wts, prior, 1.0)
        out[f"p_form_ewt{hl}"] = OM._ew([g["tgt"] for _, g in r16], hl, wts, 0.0, 1.0)
        out[f"p_form_ewc{hl}"] = OM._ew([g["car"] for _, g in r16], hl, wts, 0.0, 1.0)
    l2 = [g["pts"] for _, g in past[-2:]]
    out["p_form_dev2"] = (sum(l2) / len(l2) - shr) if l2 else 0.0
    o_all = [g["tgt"] + g["car"] for _, g in r16]
    out["p_form_odev2"] = (sum(o_all[-2:]) / len(o_all[-2:]) - sum(o_all) / len(o_all)) if o_all else 0.0
    out["p_form_hot"] = float(sum((1 if g["pts"] > shr else -1) for _, g in past[-3:])) if past else 0.0
    for k, v in OM.level_fields(past, season, pos).items():
        out["p_lvl_" + k[3:]] = v
    r24 = past[-24:]
    if r24:
        vals, ss = [g["pts"] for _, g in r24], [k[0] for k, _ in r24]
        ov = OM.OBS_VAR.get(pos, 45.0)
        for ratio in OM.KAL_RATIOS:
            out["p_form_kal" + str(ratio).replace(".", "")] = OM.kalman(vals, prior, ov, ov, ratio, ss)
        out["p_form_kal_ad"] = OM.kalman(vals, prior, ov, ov, 0.05, ss, adaptive=True)
        opp = [g["tgt"] + g["car"] for _, g in r24]
        out["p_form_kalo"] = OM.kalman(opp, 5.0, 16.0, 16.0, 0.10, ss)
        out["p_form_kalo_ad"] = OM.kalman(opp, 5.0, 16.0, 16.0, 0.10, ss, adaptive=True)
    return out


LEVEL_NAMES = (["p_lvl_shr", "p_lvl_shr_k1", "p_lvl_shr_k0"]
               + [f"p_form_{a}{hl}" for hl in OM.FORM_HL for a in ("ewp", "ewt", "ewc")]
               + ["p_form_dev2", "p_form_odev2", "p_form_hot"]
               + ["p_lvl_" + k for k in ("pl", "car", "o16", "ppo", "rel", "pl_rel", "top", "hiue")]
               + ["p_form_kal" + str(r).replace(".", "") for r in OM.KAL_RATIOS]
               + ["p_form_kal_ad", "p_form_kalo", "p_form_kalo_ad"])


def _expected_qb(view, team):
    key = ("fsg_player", "tqb", team, view.season, view.week, view.kickoff)
    memo = view.memo
    if key not in memo:
        last = view.latest("player_stats", "team", team)
        memo[key] = _game_qb(view, last) if last else None
    return memo[key]


def _date(v):
    try:
        return _dt.date.fromisoformat(str(v)[:10])
    except ValueError:
        return None


def _height(v):
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str) and "-" in v:
        a, _, b = v.partition("-")
        if a.isdigit() and b.isdigit():
            return int(a) * 12 + int(b)
    return None


CMB = (("forty", "forty"), ("bench", "bench"), ("vertical", "vertical"), ("broad", "broad_jump"), ("cone", "cone"),
       ("shuttle", "shuttle"), ("ht", "ht_in"), ("wt", "wt"))
PROFILE_NAMES = (["p_age", "p_ht", "p_wt", "p_draft_rd", "p_draft_pick", "p_draft_age", "p_undrafted", "p_exp",
                  "p_rookie", "p_cmb_speed"] + [f"p_cmb_{a}" for a, _ in CMB])


def _profile(view, row) -> dict:
    pid, season = row["pid"], int(row["season"])
    bio = view.latest("bio", "pid", pid) or {}
    dr = view.latest("draft", "pid", pid) or {}
    cb = view.latest("combine", "pid", pid) or {}
    ko = _date(row.get("kickoff_utc") or "") or _dt.date(season, 9, 1)
    out = {f"p_cmb_{a}": _num(cb, f) for a, f in CMB}
    birth = _date(bio.get("birth_date") or "")
    if birth:
        out["p_age"] = (ko - birth).days / 365.25
    elif _num(dr, "age") is not None:
        out["p_age"] = dr["age"] + (ko - _dt.date(int(dr["season"]), 5, 1)).days / 365.25
    out["p_ht"] = _height(bio.get("height")) if _height(bio.get("height")) is not None else out["p_cmb_ht"]
    out["p_wt"] = _num(bio, "weight") if _num(bio, "weight") is not None else out["p_cmb_wt"]
    out["p_draft_rd"] = _num(dr, "round")
    out["p_draft_pick"] = _num(dr, "pick") if dr else _num(bio, "draft_number")
    out["p_draft_age"] = _num(dr, "age")
    if dr or bio:
        out["p_undrafted"] = 0 if out["p_draft_pick"] is not None else 1
    start = _num(bio, "rookie_year") or _num(bio, "entry_year") or (_num(dr, "season") if dr else None)
    if start is not None:
        out["p_exp"] = season - start
        out["p_rookie"] = int(season == start)
    f, w = out["p_cmb_forty"], out["p_cmb_wt"]
    out["p_cmb_speed"] = w * 200.0 / f ** 4 if f and w else None
    return out


TEAM_NAMES = ["p_gwt", "p_gwt_s", "p_gwq", "p_tgt_wq"]


def _row(view, row) -> dict:
    """Every column of the group for one row (computed once; each registered function takes its slice)."""
    key = (row["pid"], row["season"], row["week"], view.kickoff)
    hit = view.memo.get(("fsg_player", "row"))
    if hit and hit[0] == key:
        return hit[1]
    season, pos, team = int(row["season"]), row.get("pos"), row.get("team")
    st = _state(view, row["pid"])
    win = _windows(st, season)
    ew = list(zip((w for w, _ in W_HALF), st.ew))
    prior = _prior(view, season).get(pos)
    out = {}
    for i, base, _pos, own_n in MEAN_IX:
        for w in W_GAMES:
            S, C = win[w][0], win[w][1]
            out[f"{base}_{w}"] = S[i] / C[i] if C[i] else None
            if own_n:
                out[f"{base}_{w}_n"] = C[i]
        for w, e in ew:
            out[f"{base}_{w}"] = e.E[i] / e.W[i] if e.W[i] > 0 else None
    for j, (name, _pos, _a, _b, k) in enumerate(RATE_IX):
        pr = prior[j] if prior else None
        sums = [(w, win[w][2][j], win[w][3][j]) for w in W_GAMES] + [(w, e.EN[j], e.ED[j]) for w, e in ew]
        for w, num, den in sums:
            out[f"p_{name}_{w}"] = num / den if den > 0 else None
            out[f"p_{name}_{w}_n"] = den
            out[f"p_{name}_{w}_shr"] = (num + k * pr) / (den + k) if pr is not None and den + k > 0 else None
    for k, t in enumerate(TAGS):
        for w in W_GAMES:
            out[f"p_{SRC[t][2]}_{w}_n"] = win[w][4][k]
    out["p_gwt"] = sum(n for (t, _s), n in st.teams.items() if t == team)
    out["p_gwt_s"] = st.teams.get((team, season), 0)
    qb = _expected_qb(view, team) if team else None
    q = st.qbs.get((team, qb)) if qb else None
    out["p_gwq"] = q[0] if q else 0
    out["p_tgt_wq"] = q[1] / q[0] if q else None
    out.update(_level_form(st, season, pos))
    out.update(_profile(view, row))
    view.memo[("fsg_player", "row")] = (key, out)
    return out


# ---------------------------------------------------------------------------------------------- registration
def _register(names, positions, sources, classes):
    names = list(names)

    def fn(view, row, _names=names):
        out = _row(view, row)
        return {n: out.get(n) for n in _names}
    FS.feature(GROUP, names, positions=positions, sources=sources, classes=classes)(fn)


def _src_classes(tags):
    return [SRC[t][0] for t in tags], sorted({SRC[t][3] for t in tags})


for _pos in (QB, REC, ALL):
    _tags = sorted({t for t, p, _f in _MEAN_SPEC if p == _pos} | {t for _n, p, a, b, _k in RATES if p == _pos
                                                                    for t in (a[0], b[0])} | {"st"},
                   key=TAGS.index)
    _register(_names_for(lambda p, q=_pos: p == q), _pos, *_src_classes(_tags))
_register([f"p_{SRC[t][2]}_{w}_n" for t in TAGS for w in W_GAMES], ALL, *_src_classes(TAGS))
_register(TEAM_NAMES[:2], ALL, ["player_stats"], ["game"])
_register(TEAM_NAMES[2:], REC, ["player_stats"], ["game"])
_register(LEVEL_NAMES, ALL, ["player_stats"], ["game"])
_register(PROFILE_NAMES, ALL, ["bio", "draft", "combine"], ["static"])
FS.describe_group(GROUP, job=4, windows=list(WINDOWS), means=len(MEAN_IX), rates=len(RATE_IX))
