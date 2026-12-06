"""fsg/team.py: the team as an offence (t_*) and as a defense (d_*, joined to a player's row as the opponent's o_*)
(design: reports/foundation_design.md 1.2, 1.3, 1.5, 3.2-3.5; job 6 of section 7).

Groups (table tw, one row per team and scheduled game):
  team      t_vol_*   volume: plays, dropbacks, pass attempts, carries, targets, yards and points a game; pass rate,
                      EPA and yards a play                                       (team_stats, results)
            t_pace_*  pace: both teams' plays and points a game; drives a game and plays a drive (team_stats,
                      results, def_game)
            t_proe_*  neutral-situation pass rate over expected, percentage points a play (proe_team)
            t_prot_*  protection: pressure, hit and hurry rates allowed a dropback (PFR, lag1; t_prot_n = the
                      dropbacks with PFR behind them), sack rate allowed
                      (team_stats), the rushers' yards before contact a carry (PFR)
            t_ol_*    line continuity: the share of the line's snaps taken by the five linemen with the most snaps
                      over the team's last 4 games, in the last game and over those 4 (snaps); t_ol_core_out /
                      t_ol_core_q: those five listed Out or Doubtful (status.py's expected out) / Questionable on
                      this week's report (status dependent)
            t_mix_*   position mix: WR and TE share of the team's targets, the QB's share of its carries, each
                      position's share of its fantasy points (player_stats; the RB target and carry shares are
                      role_team's t_rb_tgt_sh / t_rb_car_sh and are not repeated)
            t_state_* season state: win share this season and last, point differential a game (season, last 4),
                      the current streak (+ wins, - losses; a tie ends it)       (results); t_state_po_prob, the
                      playoff chance, and t_state_elim_late, eliminated in Week 13+, as `team_state.team_state`
                      (wrapped, decision 8)                                      (schedule, results, fixtures)
            t_qbr_*   the team's passers' ESPN QBR (play-weighted), EPA a QBR play, pass EPA a QBR play; t_qbr_n
                      the QBR plays behind them (qbr)
  team_def  d_dr_*    `def_rates.DefRates` (the research module, wrapped): what the defense allowed, shrunk to the
                      league (log ratio, or difference for EPA), windows l4, l8 (its default), s, ps; d_dr_n_<w>
                      the (weighted) games behind each
            d_abs_*   `def_absences.Absences.state` (wrapped): shares of the defense's pressures, sacks and
                      coverage snaps missing this week, players back, pressures and sacks a game, players out and
                      gone (status dependent: this week's report)
            d_pa_*    fantasy points (nflverse full PPR) allowed a game to QB, RB, WR and TE, and points allowed;
                      `_s_d` = this season's minus the league's mean a team-game this season
            d_tmix_*  target depth and location allowed: shares behind the line, short, intermediate and deep,
                      left, middle and right, end-zone targets a game, air yards a target (pbp_team, the offences
                      that faced it). `fs_facts_pbp.add` must be given the history seasons too: with the built
                      season alone, last season's pbp_team is missing and the ten d_tmix_*_ps are null.
            d_qbr_*   QBR allowed (the opposing passers', play-weighted), EPA a QBR play allowed

Mechanical duplicates are not stored: last season's points allowed minus the league (`d_pa_*_ps_d`) is `d_pa_*_ps`
less one constant a season; the def_rates season count (`d_dr_n_s`) equals `t_vol_n_s` (both the team's games
this season); last season's dropbacks with PFR (`t_prot_n_ps`) are `t_vol_db_g_ps` times last season's games
whenever PFR covers them all (every 2024 game: 17 x, on all 544 rows of 2025).

Every column name starts with one of PREFIXES (tests.test_fs_team checks it and that no name is registered by
another group).

Windows (3.3): l1, l4, l8 = the team's last 1, 4, 8 games (any season), s = this season, ps = last season. A rate
is pooled over the window (sum of numerators / sum of denominators); a `_g` metric is a mean a game. `<family>_n_<w>`
is the count behind a family's window (games, or plays where named), stored only where it varies: a window of the
last n games holds n games once a team has played n (from last season on), and last season's holds its schedule,
so t_vol_n and d_dr_n are not stored at those windows (t_vol_n_s is the games behind every t_vol_*_s, and
role.py's per-game season counts t_ez_tgt_g_s_n and t_i10_plays_g_s_n are not stored for it); t_prot_n
counts the dropbacks with PFR (s only) and t_proe_n the neutral plays.

Decisions (the simplest reading where the design left a choice):
 1. A team's games are its `team_stats` lines (as role_team). A game without a source's record (PFR not yet
    published, a season's play-by-play aggregate missing) is left out of that source's metrics in the window: the
    window stays the team's last n games, it is not shifted, and the family's `_n` counts what was used. A window
    with nothing is null. The exception is a game the source hasn't published yet (`AsOf.published`: no record of
    it and none of a later game; live, PFR, QBR and the play-by-play aggregates can trail the stats by a day or
    more): it is not one of that source's games, so the last-n windows (l1 l4 l8) of a metric reading it shift to
    the last n games it has published, as a history row (every source caught up) reads them. `UNPUB` lists each
    source's per-game fields.
 2. Only this season and last are read (no window reaches further), except the off-report table of def_absences,
    which learns from every earlier season in the facts.
 3. def_rates: the facts `def_game` (fs_facts_game.py) visible to the row rebuild `DefRates` exactly as the research
    module's own cache would (same vectors), so its league rates, shrinkage (k = 3) and season weights are its own.
    l4 / l8 = `features(n=4 / 8)`, s = `features(n=17, season_only=True)` (Week 1: no games, 0 = the league),
    ps = `features` at the season's Week 1 with n = 17 (last season's games, last season's league).
 4. def_absences: `Absences` is built from the visible `snaps` (defensive), `pfr_def` and `injuries` facts in the
    shape of its own loader, the row's own week's report added for the row's team only (its readable lines:
    decision 9).
    Its off-report chances are learned from the seasons before the row's (from 2019 here; the champion's object
    starts in 2020). Ruled out / in doubt is status.py's one table, as the module uses it.
 5. Fantasy points allowed use nflverse's `fantasy_points_ppr` (full PPR, the league's skill-position scoring
    without its distance-weighted kicking): a store fact, not Sleeper's line (that is the label).
 6. Linemen: snap-count positions T, G, C, OT, OG, OL. Report names match snap names through `sources.norm_name`
    (or the gsis id when both have it); a lineman is keyed by his PFR id (snap counts always carry it; their
    gsis id is filled for some games and not others), else gsis id, else name.
 7. QBR: ESPN's weekly file (2006+); a team-game's value is the play-weighted mean over its passers.
 8. Playoff odds: `team_state.team_state` (2,000 simulations, its own seed, no play-by-play form, no cache) on an
    nflverse-shaped schedule rebuilt from the facts known before the row's week: schedule records and results of
    earlier weeks (every season from team_state's FIRST_SEASON, for its preseason prior; an exception to decision
    2) and this season's `fixtures` for this week on. This week's lines are left out (the module would use them;
    a Thursday row cannot see Sunday's), so its games are simulated from the ratings. Eliminated = the module's
    `eliminated` (no path by the standings, or under 0.5%); late = Week 13 on. About 1 s a week.
 9. This week's report (t_ol_core_*, d_abs_*) is read through avail.py's one reader (`report_lines`: the final
    report, or a live build's merged report with Sleeper's statuses; never a bare mid-week line), one line a
    player. The reader is found among the loaded group modules (or `features_store.discover` loads them), and
    avail.py's source is folded into those two features' hashes.
Standard library only.
"""
import hashlib
import math
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import def_absences as DA  # noqa: E402
import def_rates as DR  # noqa: E402
import features_store as FS  # noqa: E402
import status as AV  # noqa: E402
import team_state as TSM  # noqa: E402
from sources import norm_name  # noqa: E402

PREFIXES = ("t_vol_", "t_pace_", "t_proe_", "t_prot_", "t_ol_", "t_mix_", "t_state_", "t_qbr_",
            "d_dr_", "d_abs_", "d_pa_", "d_tmix_", "d_qbr_")
ALL_W = ("l1", "l4", "l8", "s", "ps")
N_W = ("l4", "l8", "s", "ps")
SHORT_W = ("l4", "s", "ps")
POS = ("QB", "RB", "WR", "TE")
OL_POS = frozenset({"T", "G", "C", "OT", "OG", "OL"})

# (name, numerator, denominator or None for a mean a game); each numerator / denominator is a per-game field
VOL = [("t_vol_plays_g", "plays", None), ("t_vol_db_g", "db", None), ("t_vol_att_g", "att", None),
       ("t_vol_car_g", "car", None), ("t_vol_tgt_g", "tgt", None), ("t_vol_yds_g", "yds", None),
       ("t_vol_pts_g", "pts", None), ("t_vol_pass_rate", "db", "plays"), ("t_vol_epa_play", "epa", "plays"),
       ("t_vol_ypp", "yds", "plays")]
PACE = [("t_pace_plays_both_g", "plays_both", None), ("t_pace_pts_both_g", "pts_both", None),
        ("t_pace_dr_g", "dr", None), ("t_pace_plays_dr", "dr_plays", "dr")]
PROE = [("t_proe", "proe_sum", "proe_n")]
PROT = [("t_prot_prs_rate", "prs", "db_pfr"), ("t_prot_hit_rate", "hit", "db_pfr"),
        ("t_prot_hurry_rate", "hurry", "db_pfr"), ("t_prot_sack_rate", "sacks", "db"),
        ("t_prot_ybc", "ybc", "ybc_car")]
MIX = [("t_mix_tgt_wr_sh", "tgt_WR", "tgt_pos"), ("t_mix_tgt_te_sh", "tgt_TE", "tgt_pos"),
       ("t_mix_car_qb_sh", "car_QB", "car_pos")] + \
      [(f"t_mix_pts_{p.lower()}_sh", f"pts_{p}", "pts_pos") for p in POS]
QBR = [("t_qbr", "qbr_w", "qb_plays"), ("t_qbr_epa_play", "qbr_epa", "qb_plays"),
       ("t_qbr_pass_epa_play", "qbr_pass", "qb_plays")]
STATE = ("t_state_wpct_s", "t_state_wpct_ps", "t_state_pd_g_s", "t_state_pd_g_l4", "t_state_streak")
DR_WIN = {"l4": dict(n=4), "l8": dict(n=8), "s": dict(n=17, season_only=True), "ps": dict(n=17)}
DR_NAMES = {r: "d_dr_" + r.lower() for r in DR.RATES}
ABS = ("d_abs_rush_out", "d_abs_rush_back", "d_abs_cov_out", "d_abs_cov_back", "d_abs_sack_out", "d_abs_d_rush",
       "d_abs_d_cov", "d_abs_prs_g", "d_abs_sacks_g", "d_abs_n_out", "d_abs_n_gone")
PA = [(f"d_pa_{p.lower()}", f"pa_{p}", None) for p in POS] + [("d_pa_pts", "pts_against", None)]
TMIX = [("d_tmix_beh_sh", "tgt_beh", "tgt"), ("d_tmix_short_sh", "tgt_short", "tgt"),
        ("d_tmix_inter_sh", "tgt_mid", "tgt"), ("d_tmix_deep_sh", "tgt_deep", "tgt"),
        ("d_tmix_left_sh", "tgt_left", "tgt_loc_n"), ("d_tmix_middle_sh", "tgt_middle", "tgt_loc_n"),
        ("d_tmix_right_sh", "tgt_right", "tgt_loc_n"), ("d_tmix_ez_g", "tgt_ez", None),
        ("d_tmix_adot", "tgt_ay", "tgt_ay_n")]
DQBR = [("d_qbr", "qbr_w", "qb_plays"), ("d_qbr_epa_play", "qbr_epa", "qb_plays")]


def names(metrics, wins, n_name=None, n_wins=()):
    return [f"{m[0]}_{w}" for m in metrics for w in wins] + [f"{n_name}_{w}" for w in n_wins if n_name]


# ---------------------------------------------------------------------------------------------- windows
def windows(games, season, wins):
    """{window: games} over games (oldest first, each with "season")."""
    out = {}
    for w in wins:
        if w == "s":
            out[w] = [g for g in games if g["season"] == season]
        elif w == "ps":
            out[w] = [g for g in games if g["season"] == season - 1]
        else:
            out[w] = games[-int(w[1:]):] if games else []
    return out


def _has(g, k):
    return k is None or g.get(k) is not None


def pooled(gs, num, den):
    """Decision 1: games holding both fields; (value, games used)."""
    use = [g for g in gs if _has(g, num) and _has(g, den)]
    a = sum(g[num] for g in use)
    b = len(use) if den is None else sum(g[den] for g in use)
    return (a / b if b > 0 else None), use


def _published(games, num, den):
    """Decision 1: the games where neither field's source is unpublished."""
    return [g for g in games if not (g.get("_unpub") and (num in g["_unpub"] or den in g["_unpub"]))]


def _metric_windows(W, games, season, num, den):
    """W with each last-n window rebuilt over the games the metric's sources have published (decision 1)."""
    if not any(g.get("_unpub") for g in games):
        return W
    pub = _published(games, num, den)
    if len(pub) == len(games):
        return W
    last = [w for w in W if w not in ("s", "ps")]
    return {**W, **windows(pub, season, last)}


def rates(metrics, games, season, wins, n_name=None, n_wins=(), n_field=None):
    """Columns for `metrics` at `wins`; `n_name`_<w>: games with the first metric's fields (or the sum of
    `n_field` over them) for `n_wins`."""
    W = windows(games, season, wins)
    out = {}
    for name, num, den in metrics:
        Wm = _metric_windows(W, games, season, num, den)
        for w in wins:
            out[f"{name}_{w}"] = pooled(Wm[w], num, den)[0]
    if n_name:
        _, num, den = metrics[0]
        Wm = _metric_windows(W, games, season, num, den)
        for w in n_wins:
            use = pooled(Wm[w], num, den)[1]
            out[f"{n_name}_{w}"] = sum(g[n_field] for g in use) if n_field else len(use)
    return out


def _sum(recs, k):
    vals = [r[k] for r in recs if isinstance(r.get(k), (int, float))]
    return sum(vals) if vals else None


# ---------------------------------------------------------------------------------------------- per-game facts
def _score(view, gid, team):
    """(points for, points against) from the game's result, or (None, None)."""
    r = view.latest("results", "game_id", gid)
    if not r:
        return None, None
    if r.get("home") == team:
        return r.get("home_score"), r.get("away_score")
    if r.get("away") == team:
        return r.get("away_score"), r.get("home_score")
    return None, None


# decision 1: each source's per-game fields in team_games / def_games (a game it hasn't published leaves them out)
_QBR_F = ("qbr_w", "qbr_epa", "qbr_pass", "qb_plays")
UNPUB = {"results": ("pts", "pts_against", "pts_both"), "def_game": ("dr", "dr_plays"),
         "proe_team": ("proe_sum", "proe_n"), "pfr_pass": ("prs", "hit", "hurry", "db_pfr"),
         "pfr_rush": ("ybc", "ybc_car"), "qbr": _QBR_F,
         "player_stats": tuple(f"{k}_{p}" for k in ("tgt", "car", "pts") for p in POS) + ("tgt_pos", "car_pos",
                                                                                          "pts_pos")}
D_UNPUB = {"results": ("pts_against",), "player_stats": tuple(f"pa_{p}" for p in POS), "qbr": _QBR_F,
           "pbp_team": ("tgt", "tgt_beh", "tgt_short", "tgt_mid", "tgt_deep", "tgt_left", "tgt_middle", "tgt_right",
                        "tgt_loc_n", "tgt_ez", "tgt_ay", "tgt_ay_n")}


def _unpub(view, gid, table):
    """The fields of the sources that haven't published game gid (decision 1); empty in the history."""
    return frozenset(f for src, fs in table.items() if not view.published(src, gid) for f in fs)


def _plays(ts):
    if ts is None:
        return None
    return (ts.get("attempts") or 0) + (ts.get("sacks_suffered") or 0) + (ts.get("carries") or 0)


def team_games(view, team):
    """The team's games this season and last (decision 2), oldest first: one dict per team_stats line with every
    per-game field the offence metrics read (None where the field's source has no record). Memo per as-of week."""
    key = ("t6_games", team, view.season, view.week)
    hit = view.memo.get(key)
    if hit is not None:
        return hit
    out = []
    for ts in view.records("team_stats", "team", team):
        s = ts.get("season")
        if s is None or s < view.season - 1 or not ts.get("game_id"):
            continue
        gid = ts["game_id"]
        g = {"season": s, "week": ts.get("week"), "game_id": gid, "opp": ts.get("opp")}
        att, sk, car = ts.get("attempts") or 0, ts.get("sacks_suffered") or 0, ts.get("carries") or 0
        g.update(plays=att + sk + car, db=att + sk, att=att, car=car, tgt=ts.get("targets") or 0,
                 sacks=sk, yds=(ts.get("passing_yards") or 0) + (ts.get("rushing_yards") or 0),
                 epa=None if ts.get("passing_epa") is None and ts.get("rushing_epa") is None else
                 (ts.get("passing_epa") or 0) + (ts.get("rushing_epa") or 0))
        pf, pa = _score(view, gid, team)
        g["pts"], g["pts_against"] = pf, pa
        g["pts_both"] = None if pf is None or pa is None else pf + pa
        opp_ts = [r for r in view.records("team_stats", "game_id", gid) if r.get("team") != team]
        g["plays_both"] = g["plays"] + _plays(opp_ts[0]) if opp_ts else None
        dr = [r for r in view.records("def_game", "game_id", gid) if r.get("off") == team]
        g["dr"], g["dr_plays"] = (dr[0].get("dr_dr"), dr[0].get("dr_plays")) if dr else (None, None)
        pr = next((r for r in view.records("proe_team", "game_id", gid) if r.get("team") == team), None)
        g["proe_sum"], g["proe_n"] = (pr["proe_sum"], pr["proe_n"]) if pr else (None, None)
        pp = [r for r in view.records("pfr_pass", "game_id", gid) if r.get("team") == team]
        g["prs"], g["hit"], g["hurry"] = (_sum(pp, "times_pressured"), _sum(pp, "times_hit"),
                                          _sum(pp, "times_hurried"))
        g["db_pfr"] = g["db"] if pp else None
        pr_ = [r for r in view.records("pfr_rush", "game_id", gid) if r.get("team") == team]
        g["ybc"], g["ybc_car"] = (_sum(pr_, "rushing_yards_before_contact"), _sum(pr_, "carries")) if pr_ \
            else (None, None)
        ps = [r for r in view.records("player_stats", "game_id", gid) if r.get("team") == team]
        if ps:
            for p in POS:
                mine = [r for r in ps if r.get("position") == p]
                g[f"tgt_{p}"] = sum(r.get("targets") or 0 for r in mine)
                g[f"car_{p}"] = sum(r.get("carries") or 0 for r in mine)
                g[f"pts_{p}"] = sum(r.get("fantasy_points_ppr") or 0 for r in mine)
            g["tgt_pos"] = sum(r.get("targets") or 0 for r in ps)
            g["car_pos"] = sum(r.get("carries") or 0 for r in ps)
            g["pts_pos"] = sum(g[f"pts_{p}"] for p in POS)
        qb = [r for r in view.records("qbr", "team", team) if r.get("game_id") == gid]
        _qbr_fields(g, qb)
        g["_unpub"] = _unpub(view, gid, UNPUB)
        out.append(g)
    out.sort(key=lambda g: (g["season"], g["week"]))
    view.memo[key] = out
    return out


def _qbr_fields(g, recs):
    recs = [r for r in recs if (r.get("qb_plays") or 0) > 0]
    if not recs:
        g.update(qbr_w=None, qbr_epa=None, qbr_pass=None, qb_plays=None)
        return
    g["qb_plays"] = sum(r["qb_plays"] for r in recs)
    g["qbr_w"] = sum(r["qb_plays"] * r["qbr_total"] for r in recs) if all(
        r.get("qbr_total") is not None for r in recs) else None
    g["qbr_epa"] = _sum(recs, "epa_total")
    g["qbr_pass"] = _sum(recs, "epa_pass")


# ---------------------------------------------------------------------------------------------- team (offence)
SRC_T = ["team_stats", "results", "def_game", "proe_team", "pfr_pass", "pfr_rush", "player_stats", "qbr"]


@FS.feature("team", names(VOL, ALL_W, "t_vol_n", ("s",)), table="tw", sources=["team_stats", "results"],
            classes=["game"])
def volume(view, row):
    return rates(VOL, team_games(view, row["team"]), row["season"], ALL_W, "t_vol_n", ("s",))


@FS.feature("team", names(PACE, SHORT_W), table="tw", sources=["team_stats", "results", "def_game"],
            classes=["game"])
def pace(view, row):
    return rates(PACE, team_games(view, row["team"]), row["season"], SHORT_W)


@FS.feature("team", names(PROE, ALL_W, "t_proe_n", N_W), table="tw", sources=["proe_team", "team_stats"],
            classes=["game"])
def proe(view, row):
    return rates(PROE, team_games(view, row["team"]), row["season"], ALL_W, "t_proe_n", N_W, n_field="proe_n")


@FS.feature("team", names(PROT, ("l1",) + N_W, "t_prot_n", ("s",)), table="tw",
            sources=["pfr_pass", "pfr_rush", "team_stats"], classes=["game", "lag1"])
def protection(view, row):
    return rates(PROT, team_games(view, row["team"]), row["season"], ("l1",) + N_W, "t_prot_n", ("s",),
                 n_field="db_pfr")


@FS.feature("team", names(MIX, SHORT_W), table="tw", sources=["player_stats", "team_stats"], classes=["game"])
def mix(view, row):
    return rates(MIX, team_games(view, row["team"]), row["season"], SHORT_W)


@FS.feature("team", names(QBR, SHORT_W, "t_qbr_n", ("s", "ps")), table="tw", sources=["qbr", "team_stats"],
            classes=["game"])
def qbr(view, row):
    return rates(QBR, team_games(view, row["team"]), row["season"], SHORT_W, "t_qbr_n", ("s", "ps"),
                 n_field="qb_plays")


@FS.feature("team", list(STATE), table="tw", sources=["results", "team_stats"], classes=["game"])
def state(view, row):
    s = row["season"]
    games = [g for g in team_games(view, row["team"]) if g["pts"] is not None and g["pts_against"] is not None]
    out = {}
    for name, ss in (("t_state_wpct_s", s), ("t_state_wpct_ps", s - 1)):
        gs = [g for g in games if g["season"] == ss]
        out[name] = sum(1.0 if g["pts"] > g["pts_against"] else 0.5 if g["pts"] == g["pts_against"] else 0.0
                        for g in gs) / len(gs) if gs else None
    cur = [g for g in games if g["season"] == s]
    out["t_state_pd_g_s"] = sum(g["pts"] - g["pts_against"] for g in cur) / len(cur) if cur else None
    l4 = games[-4:]
    out["t_state_pd_g_l4"] = sum(g["pts"] - g["pts_against"] for g in l4) / len(l4) if l4 else None
    streak = 0
    for g in reversed(cur):
        d = g["pts"] - g["pts_against"]
        if d == 0 or (streak > 0 and d < 0) or (streak < 0 and d > 0):
            break
        streak += 1 if d > 0 else -1
    out["t_state_streak"] = streak if cur else None
    return out


ODDS = ("t_state_po_prob", "t_state_elim_late")
LATE_WEEK = 13


def _odds(view):
    """team_state's {team: state} before this week (decision 8). Memo per as-of week."""
    key = ("t6_odds", view.season, view.week)
    hit = view.memo.get(key)
    if hit is not None:
        return hit
    s, cut = view.season, (view.season, view.week)
    res = {r["game_id"]: r for r in view.records("results") if r["known"] < cut}
    sched, seen = [], set()
    for r in view.records("schedule"):
        if r["known"] < cut and TSM.FIRST_SEASON <= r["season"] <= s:
            x = res.get(r["game_id"], {})
            sched.append({"season": r["season"], "game_type": "REG", "week": r["week"], "home_team": r["home"],
                          "away_team": r["away"], "home_score": x.get("home_score"), "away_score": x.get("away_score"),
                          "spread_line": r.get("spread"), "total_line": r.get("total")})
            seen.add(r["game_id"])
    fx = [r for r in view.records("fixtures")
          if r["season"] == s and r["week"] >= view.week and r["game_id"] not in seen]
    sched += [{"season": s, "game_type": "REG", "week": r["week"], "home_team": r["home"], "away_team": r["away"]}
              for r in fx]
    if not fx or s < TSM.FIRST_SEASON:
        hit = {}
    else:
        TSM._PRIOR_CACHE.clear()   # keyed by the list's id: never let another view's schedule answer
        hit = TSM.team_state(SimpleNamespace(schedule=sched, current=s), s, view.week, cache=False, epa=False)
    view.memo[key] = hit
    return hit


@FS.feature("team", list(ODDS), table="tw", sources=["schedule", "results", "fixtures"],
            classes=["pregame", "game", "static"])
def odds(view, row):
    st = _odds(view).get(row["team"])
    if not st:
        return {}
    return {"t_state_po_prob": st["playoff_prob"],
            "t_state_elim_late": int(bool(st["eliminated"]) and row["week"] >= LATE_WEEK)}


def _ol_core(view, team):
    """(core five {key: name}, [(game, {key: snaps}, OL snaps)] for the last 4 games) from snap counts."""
    games = team_games(view, team)[-4:]
    per = []
    tot = {}
    for g in games:
        rows = [r for r in view.records("snaps", "game_id", g["game_id"])
                if r.get("team") == team and r.get("position") in OL_POS and (r.get("offense_snaps") or 0) > 0]
        m = {}
        for r in rows:
            k = r.get("pfr_id") or r.get("pid") or norm_name(r.get("player", ""))
            m[k] = m.get(k, 0) + r["offense_snaps"]
            t = tot.setdefault(k, [0, r.get("player", ""), None])
            t[0] += r["offense_snaps"]
            t[2] = t[2] or r.get("pid")
        per.append((g, m, sum(m.values())))
    core = sorted(tot.items(), key=lambda x: (-x[1][0], str(x[0])))[:5]
    return {k: (v[1], v[2]) for k, v in core}, per


@FS.feature("team", ["t_ol_cont_l1", "t_ol_cont_l4"], table="tw", sources=["snaps", "team_stats"],
            classes=["game"])
def ol_continuity(view, row):
    core, per = _ol_core(view, row["team"])
    per = [p for p in per if p[2] > 0]
    if not per or len(core) < 5:
        return {"t_ol_cont_l1": None, "t_ol_cont_l4": None}

    def share(ps):
        return sum(sum(v for k, v in m.items() if k in core) for _, m, _ in ps) / sum(t for _, _, t in ps)
    return {"t_ol_cont_l1": share(per[-1:]), "t_ol_cont_l4": share(per)}


def _avail():
    """The loaded avail group module (decision 9): discover's `fsg_avail` or a fresh registry's copy."""
    path = (FS.FSG_DIR / "avail.py").resolve()
    for name, m in list(sys.modules.items()):
        f = getattr(m, "__file__", None) if name.endswith("_avail") else None
        if f and Path(f).resolve() == path and hasattr(m, "report_lines"):
            return m
    FS.discover()
    return sys.modules["fsg_avail"]


def _report_lines(view, team):
    return _avail().report_lines(view, "team", team)


@FS.feature("team", ["t_ol_core_out", "t_ol_core_q"], table="tw", sources=["snaps", "injuries", "team_stats"],
            classes=["game", "report"], status_dependent=True)
def ol_report(view, row):
    core, per = _ol_core(view, row["team"])
    if len(core) < 5:
        return {"t_ol_core_out": None, "t_ol_core_q": None}
    rep = {}
    for r in _report_lines(view, row["team"]):
        if r.get("status"):
            rep[r.get("pid") or ""] = r["status"]
            rep[norm_name(r.get("full_name", ""))] = r["status"]
    out = q = 0
    for k, (name, pid) in core.items():
        st = rep.get(pid) if pid and pid in rep else rep.get(norm_name(name))
        if st is None:
            continue
        if AV.expected_out(st):
            out += 1
        elif AV.is_questionable(st):
            q += 1
    return {"t_ol_core_out": out, "t_ol_core_q": q}


# ---------------------------------------------------------------------------------------------- team_def (defense)
def _def_rates(view):
    """def_rates.DefRates over the def_game facts visible this week (decision 3). Memo per as-of week."""
    key = ("t6_dr", view.season, view.week)
    hit = view.memo.get(key)
    if hit is None:
        aggs = {}
        for r in view.records("def_game"):
            if r["season"] < view.season - 1:
                continue
            v = [float(r.get("dr_" + f, 0.0)) if f != "games" else 1.0 for f in DR.GF]
            aggs.setdefault(r["season"], {"g": {}})["g"][f"{r['week']}|{r['off']}|{r['team']}"] = v
        hit = view.memo[key] = DR.DefRates(aggs)
    return hit


DR_N = ("l4", "l8")   # games behind a window (ps: last season's schedule, constant; s: equals t_vol_n_s)
DR_COLS = [f"{DR_NAMES[r]}_{w}" for r in DR.RATES for w in DR_WIN] + [f"d_dr_n_{w}" for w in DR_N]


@FS.feature("team_def", DR_COLS, table="tw", sources=["def_game"], classes=["game"])
def def_rates(view, row):
    d, t, s, w = _def_rates(view), row["team"], row["season"], row["week"]
    out = {}
    for wn, kw in DR_WIN.items():
        at = 1 if wn == "ps" else w
        vals = d.features(t, s, at, k=3.0, side="def", **kw)
        for r in DR.RATES:
            v = vals.get(r)
            out[f"{DR_NAMES[r]}_{wn}"] = v if v is None or math.isfinite(v) else None
        if wn in DR_N:
            out[f"d_dr_n_{wn}"] = d.window(t, s, at, kw["n"], "def", season_only=kw.get("season_only", False))[1]
    return out


def _abs_data(view, recs_by_source, seasons, cut):
    """def_absences' loader shape from fact records of `seasons` known before `cut`."""
    data = {s: {"snaps": [], "pfr": [], "inj": []} for s in seasons}
    for r in recs_by_source["snaps"]:
        if r["season"] in data and r["known"] < cut and (r.get("defense_snaps") or 0) > 0:
            data[r["season"]]["snaps"].append({"week": r["week"], "player": r.get("player", ""),
                                               "pfr_player_id": r.get("pfr_id") or "", "team": r.get("team"),
                                               "position": r.get("position") or "",
                                               "defense_pct": r.get("defense_pct") or 0,
                                               "defense_snaps": r.get("defense_snaps")})
    for r in recs_by_source["pfr_def"]:
        if r["season"] in data and r["known"] < cut:
            data[r["season"]]["pfr"].append({"week": r["week"], "team": r.get("team"),
                                             "pfr_player_id": r.get("pfr_id") or "",
                                             "pfr_player_name": r.get("name", ""),
                                             **{k: r.get(k) for k in ("def_pressures", "def_sacks", "def_times_hitqb",
                                                                      "def_times_hurried", "def_ints")}})
    for r in recs_by_source["injuries"]:
        if r["season"] in data and r["known"] < cut and r.get("position") in DA.INJ_POS:
            data[r["season"]]["inj"].append(_inj(r))
    return data


def _inj(r):
    return {"week": r["week"], "team": r.get("team"), "full_name": r.get("full_name", ""),
            "position": r.get("position", ""), "report_status": r.get("status") or "",
            "practice_status": r.get("practice") or "", "report_primary_injury": r.get("injury") or ""}


def _schedule(view, seasons):
    return [{"season": r["season"], "week": r["week"], "home_team": r["home"], "away_team": r["away"],
             "game_type": "REG"} for r in view.records("schedule") if r["season"] in seasons]


def _absences(view):
    """def_absences.Absences for this as-of week (decision 4): this season's and last season's facts known before
    the week, and the off-report table learned once per season from every earlier season."""
    s, cut = view.season, (view.season, view.week)
    key = ("t6_abs", s, view.week)
    hit = view.memo.get(key)
    if hit is not None:
        return hit
    recs = {k: view.records(k) for k in ("snaps", "pfr_def", "injuries")}
    a = DA.Absences(_abs_data(view, recs, {s - 1, s}, cut), _schedule(view, {s - 1, s}))
    ok = ("t6_abs_off", s)
    if ok not in view.memo:
        early = sorted({r["season"] for r in recs["snaps"] if r["season"] < s})
        b = DA.Absences(_abs_data(view, recs, set(early), (s, 0)), _schedule(view, set(early)))
        view.memo[ok] = b.off_report_table(s)
    a._off[s] = view.memo[ok]
    view.memo[key] = a
    return a


@FS.feature("team_def", list(ABS), table="tw", sources=["snaps", "pfr_def", "injuries", "schedule"],
            classes=["game", "lag1", "report", "pregame"], status_dependent=True)
def absences(view, row):
    a, t, s, w = _absences(view), row["team"], row["season"], row["week"]
    rep = {}
    for r in _report_lines(view, t):
        if r.get("position") in DA.INJ_POS:
            x = _inj(r)
            rep[norm_name(x["full_name"])] = {"status": x["report_status"] or None, "pos": x["position"],
                                              "name": x["full_name"], "injury": x["report_primary_injury"],
                                              "practice": x["practice_status"]}
    a.report[(s, w, t)] = rep
    if rep:
        a.reported.add((s, w))
    st = a.state(t, s, w)
    a.report.pop((s, w, t), None)
    if not st:
        return {}
    return {"d_abs_rush_out": st["rush_out"], "d_abs_rush_back": st["rush_back"], "d_abs_cov_out": st["cov_out"],
            "d_abs_cov_back": st["cov_back"], "d_abs_sack_out": st["sack_out"], "d_abs_d_rush": st["d_rush"],
            "d_abs_d_cov": st["d_cov"], "d_abs_prs_g": st["pressures_pg"], "d_abs_sacks_g": st["sacks_pg"],
            "d_abs_n_out": len(st["out"]), "d_abs_n_gone": len(st["gone"])}


def def_games(view, team):
    """The defense's games this season and last, oldest first: points allowed by position (the opposing players'
    player_stats lines), target depth and location allowed (the opposing offence's pbp_team record), QBR allowed.
    Memo per as-of week."""
    key = ("t6_dgames", team, view.season, view.week)
    hit = view.memo.get(key)
    if hit is not None:
        return hit
    out = []
    for g0 in team_games(view, team):
        gid = g0["game_id"]
        g = {"season": g0["season"], "week": g0["week"], "game_id": gid, "pts_against": g0["pts_against"]}
        ps = [r for r in view.records("player_stats", "game_id", gid) if r.get("team") not in (None, team)]
        for p in POS:
            g[f"pa_{p}"] = sum(r.get("fantasy_points_ppr") or 0 for r in ps if r.get("position") == p) if ps else None
        pb = [r for r in view.records("pbp_team", "game_id", gid) if r.get("team") not in (None, team)]
        for f in ("tgt", "tgt_beh", "tgt_short", "tgt_mid", "tgt_deep", "tgt_left", "tgt_middle", "tgt_right",
                  "tgt_loc_n", "tgt_ez", "tgt_ay", "tgt_ay_n"):
            g[f] = pb[0].get(f, 0) if pb else None
        _qbr_fields(g, [r for r in view.records("qbr", "game_id", gid) if r.get("team") not in (None, team)])
        g["_unpub"] = _unpub(view, gid, D_UNPUB)
        out.append(g)
    view.memo[key] = out
    return out


def _league_pa(view):
    """{season: {field: mean a team-game}} of points allowed by position over the visible games (memo per week)."""
    key = ("t6_lgpa", view.season, view.week)
    hit = view.memo.get(key)
    if hit is None:
        tot, games = {}, {}
        for r in view.records("player_stats"):
            s = r.get("season")
            if s is None or s < view.season - 1 or r.get("position") not in POS or not r.get("game_id"):
                continue
            d = tot.setdefault(s, {})
            d[r["position"]] = d.get(r["position"], 0.0) + (r.get("fantasy_points_ppr") or 0)
            games.setdefault(s, set()).add((r["game_id"], r.get("team")))
        for r in view.records("results"):
            s = r.get("season")
            if s is None or s < view.season - 1:
                continue
            d = tot.setdefault(s, {})
            d["pts"] = d.get("pts", 0.0) + (r.get("home_score") or 0) + (r.get("away_score") or 0)
            d["_g"] = d.get("_g", 0) + 2
        hit = {}
        for s, d in tot.items():
            n = len(games.get(s, ()))
            hit[s] = {p: d.get(p, 0.0) / n for p in POS if n}
            if d.get("_g"):
                hit[s]["pts"] = d["pts"] / d["_g"]
        view.memo[key] = hit
    return hit


PA_D = [f"{m[0]}_s_d" for m in PA]   # _ps_d would be _ps less one constant a season: not stored


@FS.feature("team_def", names(PA, N_W) + PA_D, table="tw", sources=["player_stats", "results", "team_stats"],
            classes=["game"])
def points_allowed(view, row):
    s = row["season"]
    games = def_games(view, row["team"])
    out = rates(PA, games, s, N_W)
    lg = _league_pa(view)
    for name, field, _ in PA:
        p = field[3:] if field.startswith("pa_") else "pts"
        v, m = out.get(f"{name}_s"), lg.get(s, {}).get(p)
        out[f"{name}_s_d"] = None if v is None or m is None else v - m
    return out


@FS.feature("team_def", names(TMIX, SHORT_W, "d_tmix_n", ("s", "ps")), table="tw",
            sources=["pbp_team", "team_stats"], classes=["game"])
def target_mix_allowed(view, row):
    return rates(TMIX, def_games(view, row["team"]), row["season"], SHORT_W, "d_tmix_n", ("s", "ps"),
                 n_field="tgt")


@FS.feature("team_def", names(DQBR, SHORT_W), table="tw", sources=["qbr", "team_stats"], classes=["game"])
def qbr_allowed(view, row):
    return rates(DQBR, def_games(view, row["team"]), row["season"], SHORT_W)


def _fold_avail_source():
    """Decision 9: a change to the report reader rebuilds the two features that read it."""
    try:
        h = hashlib.sha256((FS.FSG_DIR / "avail.py").read_bytes()).hexdigest()
    except OSError:
        h = "<missing>"
    for f in FS.REGISTRY.features:
        if f.fn in (ol_report, absences):
            f.src_hash = hashlib.sha256((f.src_hash + h).encode()).hexdigest()[:16]


_fold_avail_source()
