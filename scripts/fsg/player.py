"""fsg/player.py: the player group of the feature store (design: reports/foundation_design.md, 1.1, 1.3, 1.5, 3.3,
3.4; Phase 2 job 4).

Every column is a pure function of the facts a row's `AsOf` view can see. The group reads the sources
player_stats (S1), snaps (S3), usage_ep (S10), pfr_pass/pfr_rush/pfr_rec (S11), ngs_pass/ngs_rush/ngs_rec (S12),
bio (S7), draft and combine (S16). Columns are generated from tables (`MEANS`, `RATES`, `WINDOWS`), not written
one by one. Every name starts with `p_` and none with another group's declared prefixes (`FOREIGN_PREFIXES`,
fsg/role.py's), so no name can clash with theirs.

Windows (3.3; seven): l1 l4 = his last n games played; s = this season to date; ps = last season (all of it);
c = career, capped at the last `CAREER_SEASONS` (3) seasons: this season to date and the two before it, so `c`
means the same on a 2020 row as on a 2026 row (the facts start in 2019, so 2020 rows see two); h2 h4 =
exponentially weighted over every game he played, half-life in games.

Columns (pw, entity `p`):
  p_<field>_<w>                 per-game mean of a count over the window (`MEANS`, S1 fields keep their names)
  p_snap_ / p_ep_ / p_pfr_ / p_ngs_rush_ / p_ngs_pass_<field>_<w>    the same for the other sources
  p_<field>_<w>_n               games with the field known, for the S1 fields that can be blank in a played game
                                (`NULLABLE`: EPA); l1 l4 s ps c
  p_<src>_<w>_n                 games in the window with a record of that source (src: games = S1, snap, ep,
                                pfr_pass, pfr_rush, pfr_rec, ngs_pass, ngs_rush, ngs_rec), registered only at the
                                positions the source publishes (`SRC`); l1 l4 s ps c
  p_<rate>_<w>                  a rate pooled over the window: sum of numerators / sum of denominators (`RATES`)
  p_den_<denominator>_<w>_n     the denominator behind a rate (weighted at h2 h4), one column per distinct
                                (numerator source, denominator): rates that divide by the same thing over the same
                                games share it. `RATE_N` maps each rate to its count (below); `N_COLS` does it per
                                column (`p_catch_rate_s` -> `p_den_targets_s_n`)
  p_<rate>_<w>_shr              only for the rates the champion shrinks (`SHRUNK`): rush_pts_per_car,
                                rec_pts_per_tgt, ybc/yaco/brk_per_car, pts_per_opp; raw + `_n` elsewhere
  p_gwt, p_gwt_s                games with the row's team (career, this season)
  p_gwq, p_wq_tgt               games with the team's expected QB, and his targets a game in them (RB WR TE)
  p_age, p_ht, p_wt, p_cmb_*, p_draft_*, p_undrafted, p_exp, p_rookie     the profile, as of the row
  p_lvl_*, p_form_*             the tested-and-dropped level and form variants (1.3), by own_model's functions

Rate -> its `_n` (`p_<rate>_<w>` -> `p_den_<x>_<w>_n`; after `_w_`: the numerator's source when it is neither
the denominator's own nor S1, or a NULLABLE S1 numerator; the table is checked against `RATE_N` by the tests):
  targets                           catch_rate yds_per_tgt adot rec_td_rate rec_pts_per_tgt
  receptions                        yds_per_rec yac_per_rec
  receiving_air_yards               racr
  snap_offense_snaps                targets_per_snap opp_per_snap pts_per_snap
  targets_w_pfr_rec                 drop_rate pfr_receiving_rat
  ep_rec_attempt_team               ep_tgt_share
  ep_rec_fantasy_points_exp         ep_rec_eff
  carries                           yds_per_car rush_td_rate rush_pts_per_car
  opp                               pts_per_opp
  pfr_carries                       ybc_per_car yaco_per_car brk_per_car
  ep_rush_attempt_team              ep_car_share
  ep_total_fantasy_points_exp_team  ep_xfp_share
  ep_total_fantasy_points_exp       ep_eff
  attempts                          comp_pct yds_per_att pass_td_rate int_rate air_per_att
  passing_air_yards                 pacr
  dropbacks                         sack_rate
  dropbacks_w_pfr_pass              pressure_rate
  attempts_w_pfr_pass               bad_throw_rate pass_drop_rate
  ep_pass_fantasy_points_exp        ep_pass_eff
  attempts_w_passing_cpoe           passing_cpoe
  ngs_pass_attempts                 ngs_pass_comp_rate ngs_pass_avg_time_to_throw ngs_pass_avg_intended_air_yards
                                    ngs_pass_avg_air_yards_differential ngs_pass_aggressiveness
                                    ngs_pass_avg_air_yards_to_sticks ngs_pass_passer_rating
                                    ngs_pass_expected_completion_percentage
                                    ngs_pass_completion_percentage_above_expectation ngs_pass_avg_air_distance
  ngs_pass_completions              ngs_pass_avg_completed_air_yards
  ngs_rush_rush_attempts            ngs_rush_avg_rush_yards ngs_rush_rush_yards_over_expected_per_att
                                    ngs_rush_efficiency ngs_rush_percent_attempts_gte_eight_defenders
                                    ngs_rush_avg_time_to_los ngs_rush_rush_pct_over_expected
  ngs_rec_targets                   ngs_rec_catch_rate ngs_rec_avg_cushion ngs_rec_avg_separation
                                    ngs_rec_avg_intended_air_yards ngs_rec_percent_share_of_intended_air_yards
  ngs_rec_receptions                ngs_rec_avg_yac ngs_rec_avg_expected_yac ngs_rec_avg_yac_above_expectation

Decisions (where the job left a choice; the simplest reading):
 1. A game he played = an S1 (player_stats) record, as `own_model.History`. The other sources are aligned to those
    games by game_id; a played game with no record of a source counts toward neither that source's means nor its
    `_n`. A record of another source for a game with no S1 record is not read.
 2. A blank field is unknown (left out of its mean); the means' `_n` is the source's count of games, except for the
    S1 fields that are blank in played games (`NULLABLE`), which carry their own `_n`.
 3. l1 l4 cross seasons (the last n games he played); `ps` is last season whole; h2/h4 decay over every game he
    played (no extra decay at a season break) and carry no `_n` for means or sources.
 4. Rates are ratios of sums over games where numerator and denominator are both known. A shared `_n` is the
    denominator's sum (weighted at h2/h4) over the games where the denominator is known and the numerator's source
    has a record (for a NULLABLE S1 numerator, where it is known: its own count). A numerator field blank in a
    record of its source is rare (NGS's avg_yac / avg_cushion in about 1 game in 1,000, nearly all with 0
    receptions, which adds 0 to the denominator either way); such a game is left out of that rate only.
 5. Averages and percentages are pooled, never a mean of per-game rates: where the facts hold the numerator and
    denominator, a rate of the two (PFR's drop / bad-throw / pressure percentages are drop_rate, pass_drop_rate,
    bad_throw_rate, pressure_rate; its yards before / after contact a carry are ybc/yaco_per_car; NGS completion
    and catch percentages, average rush yards and RYOE per attempt from NGS's own counts; PACR and RACR from
    yards and air yards). Where only the per-game average is published, it is weighted by its natural volume
    (`_wavg`): CPOE and the NGS passing averages by attempts (completed air yards by completions), NGS rushing by
    rush attempts, NGS receiving by targets (YAC fields by receptions), PFR's passer rating when targeted by S1
    targets. Kept as per-game means: shares of the team's volume (target_share, air_yards_share, wopr,
    offense_pct, st_pct), whose denominator is the team's (about constant from game to game, so the per-game mean
    is already the volume-weighted one) and can't be recovered on a game where his own count is 0; and the NGS
    maxima (max_air_distance, max_completed_air_distance).
 6. `_shr` = (num + K x prior) / (den + K) with the champion's K (PPC 20 carries, PPT 15 targets, broken tackles
    / contact yards 60 carries, points per opportunity 20); the prior is the league's rate at his position over
    all of last season (point-in-time: every row of season s sees season s-1 whole). No last season in the facts:
    `_shr` null.
 7. A rookie (no games): every window value is null and every `_n` is 0; `_shr` is the prior. The form deviations
    (p_form_dev2, p_form_odev2, p_form_hot) are null too (3.4: unknown, no history), not 0.
 8. Points in the level and form variants are nflverse's `fantasy_points_ppr` (as `own_model.History`); the
    variants call `own_model.level_fields`, `_ew` and `kalman` with its constants: p_lvl_pl/car/o16/ppo/rel/
    pl_rel/top/hiue, p_lvl_shr (K 3, the champion's om_shr), p_lvl_shr_k1 and p_lvl_shr_k0 (weaker shrinkage),
    p_form_ewp/ewt/ewc 1-4, dev2, odev2, hot, kal002/kal005/kal015/kal_ad, kalo, kalo_ad. Calibration tiers
    are not features and are not stored.
 9. The team's expected QB (for p_gwq) = the player with the most pass attempts for that team in the team's
    latest game the view can see. A QB change announced this week is not known here (the availability group's).
10. Profile: the latest bio record as of the row (birth date, height, weight, rookie and entry year, draft number),
    falling back to the combine (height, weight) and the draft (age at the draft). Age is at the row's kickoff.
    p_exp = season - rookie year (else entry year, else draft year); p_undrafted = 1 when bio or draft says he
    has a record but no pick. Text fields (college, position detail) are not stored.
11. Only offensive and return stats are windowed (QB RB WR TE rows); defensive, kicking and punting S1 columns
    belong to the K/DEF phase; return stats and special-teams TDs are registered at RB WR TE (punt return yards
    at RB WR), the positions where they are ever non-zero in 2019-26. A source's columns are registered only at the positions it publishes (2019-26
    data: NGS passing QB only, NGS rushing RB only, NGS receiving WR and TE only; PFR passing QB, PFR receiving
    RB WR TE).
12. Speed: one state per player in `view.memo`, extended game by game with the games the view can see (never a
    later one): per-season sums, exponentially weighted sums, the last 4 games and the last 40 for the level
    variants. It is rebuilt from the view's records when it can't be extended: fewer visible games than it holds
    (rows out of order), or a record of another source newly visible for a game already in it (a lagged source
    such as PFR published after the game's S1 line). Every column of a row is computed once (`_row`) and each
    registered function returns its slice.
13. A played game a source hasn't published yet (`AsOf.published`: no record of that game and none of a later
    game) is not one of that source's games: l1/l4 read each quantity's last n games among those where every
    source it reads is published (S1 always is), and h2/h4 neither decay nor add it for those quantities. Live,
    nflverse publishes the stats on game night and snap counts, PFR, expected points and NGS a day or more later,
    so a next-week row built in between read the snap share of the game just played as null (and its rates and
    counts as empty); now it reads the last game with snaps, as a history row (every source caught up) does. A
    game a source lacks while it has published a later one is a game with no records (decision 1), as before.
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
PREFIX = "p_"
FOREIGN_PREFIXES = ("p_pbp_", "p_tgt_", "p_car_", "p_trail_", "p_role_")   # declared by fsg/role.py
QB, RB, WT = ("QB",), ("RB",), ("WR", "TE")
REC, ALL = ("RB", "WR", "TE"), ("QB", "RB", "WR", "TE")
W_GAMES = ("l1", "l4", "s", "ps", "c")
W_HALF = (("h2", 2.0), ("h4", 4.0))
WINDOWS = W_GAMES + tuple(w for w, _ in W_HALF)
LAST = (("l1", 1), ("l4", 4))
RECENT = max(n for _w, n in LAST)
UNPUB_SPARE = 4            # games kept beyond RECENT, so l4 still finds 4 games behind unpublished ones (decision 13)
CAREER_SEASONS = 3

# tag: (facts source, column prefix, count name, class, positions where the source publishes)
SRC = {"st": ("player_stats", "", "games", "game", ALL), "sn": ("snaps", "snap_", "snap", "game", ALL),
       "ep": ("usage_ep", "ep_", "ep", "game", ALL), "pp": ("pfr_pass", "pfr_", "pfr_pass", "lag1", QB),
       "pr": ("pfr_rush", "pfr_", "pfr_rush", "lag1", ALL), "pc": ("pfr_rec", "pfr_", "pfr_rec", "lag1", REC),
       "np": ("ngs_pass", "ngs_pass_", "ngs_pass", "game", QB), "nr": ("ngs_rush", "ngs_rush_", "ngs_rush", "game", RB),
       "nc": ("ngs_rec", "ngs_rec_", "ngs_rec", "game", WT)}
TAGS = tuple(SRC)
OTHER = TAGS[1:]

_PASS = ("completions attempts passing_yards passing_tds passing_interceptions sacks_suffered sack_yards_lost "
         "sack_fumbles_lost passing_air_yards passing_yards_after_catch passing_first_downs passing_epa "
         "passing_2pt_conversions passing_10 passing_16 passing_20 passing_40")
_RUSH = ("carries rushing_yards rushing_tds rushing_fumbles_lost rushing_first_downs rushing_epa "
         "rushing_2pt_conversions rushing_10 rushing_12 rushing_20 rushing_40")
_RECV = ("targets receptions receiving_yards receiving_tds receiving_fumbles_lost receiving_air_yards "
         "receiving_yards_after_catch receiving_first_downs receiving_epa receiving_2pt_conversions receiving_10 "
         "receiving_16 receiving_20 receiving_40 target_share air_yards_share wopr")
_MISC = "fantasy_points_ppr fantasy_points fumbles_lost_total"
_RET = "special_teams_tds punt_returns kickoff_returns kickoff_return_yards"   # never non-zero for a QB, 2019-26
# (tag, positions, fields): a per-game mean at every window
MEANS = (
    ("st", QB, _PASS), ("st", ALL, _RUSH), ("st", REC, _RECV), ("st", ALL, _MISC), ("st", REC, _RET),
    ("st", ("RB", "WR"), "punt_return_yards"),                                     # never non-zero for a TE either
    ("sn", ALL, "offense_snaps offense_pct st_snaps st_pct"),
    ("ep", QB, "pass_attempt pass_air_yards pass_completions_exp pass_yards_gained_exp pass_touchdown_exp "
               "pass_first_down_exp pass_interception_exp pass_fantasy_points_exp pass_fantasy_points_diff"),
    ("ep", REC, "rec_attempt rec_air_yards receptions_exp rec_yards_gained_exp rec_touchdown_exp rec_first_down_exp "
                "rec_interception_exp rec_fantasy_points_exp rec_fantasy_points_diff"),
    ("ep", ALL, "rush_attempt rush_yards_gained_exp rush_touchdown_exp rush_first_down_exp rush_fantasy_points_exp "
                "rush_fantasy_points_diff total_yards_gained_exp total_touchdown_exp total_first_down_exp "
                "total_fantasy_points_exp total_fantasy_points_diff"),
    ("pp", QB, "passing_drops passing_bad_throws times_sacked times_blitzed times_hurried times_hit times_pressured"),
    ("pr", ALL, "rushing_yards_before_contact rushing_yards_after_contact rushing_broken_tackles"),
    ("pc", REC, "receiving_broken_tackles receiving_drop receiving_int"),
    ("np", QB, "max_completed_air_distance max_air_distance"),
    ("nr", RB, "expected_rush_yards rush_yards_over_expected"),
)
NULLABLE = frozenset({"passing_epa", "passing_cpoe", "rushing_epa", "receiving_epa"})


def _num(r, k):
    v = r.get(k) if r is not None else None
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _lin(*terms):
    """A derived per-game field: sum of coefficient x field; None if any field is unknown."""
    def f(r, _recs):
        tot = 0.0
        for c, k in terms:
            v = _num(r, k)
            if v is None:
                return None
            tot += c * v
        return tot
    return f


def _prod(field, wtag, wfield):
    """A published per-game average times its volume (the volume may be another source's: PFR rating x S1 targets)."""
    def f(r, recs):
        a, b = _num(r, field), _num(recs.get(wtag), wfield)
        return a * b if a is not None and b is not None else None
    return f


# derived per-game fields: (tag, name) -> fn(the tag's record, every record of the game by tag)
DERIVED = {
    ("st", "_recpts"): _lin((1, "receptions"), (0.1, "receiving_yards"), (6, "receiving_tds")),
    ("st", "_rushpts"): _lin((0.1, "rushing_yards"), (6, "rushing_tds")),
    ("st", "_opp"): _lin((1, "targets"), (1, "carries")),
    ("st", "_dropbacks"): _lin((1, "attempts"), (1, "sacks_suffered")),
}
BASE: dict = {}            # derived product field -> the published field it weights


def _wavg(tag, pos, fields, weight, wtag=None):
    """Rates for published per-game averages, pooled with their natural volume as the weight. The weight is the
    average's own source's or S1's (decision 13 reads a product as its own source's: S1 is published with every
    game); a weight from a third source would need F_DEPS to read it, so it is refused."""
    wtag = wtag or tag
    if wtag not in (tag, "st"):
        raise ValueError(f"{tag} {fields}: a weight from {wtag} (a third source) is not read by decision 13")
    out = []
    for f in fields.split():
        d = f"_{f}_x_{weight}"
        DERIVED[(tag, d)] = _prod(f, wtag, weight)
        BASE[d] = f
        out.append((SRC[tag][1] + f, pos, (tag, d), (wtag, weight)))
    return out


# (name, positions, numerator (tag, field), denominator (tag, field))
RATES = tuple(
    [("catch_rate", REC, ("st", "receptions"), ("st", "targets")),
     ("yds_per_tgt", REC, ("st", "receiving_yards"), ("st", "targets")),
     ("yds_per_rec", REC, ("st", "receiving_yards"), ("st", "receptions")),
     ("adot", REC, ("st", "receiving_air_yards"), ("st", "targets")),
     ("yac_per_rec", REC, ("st", "receiving_yards_after_catch"), ("st", "receptions")),
     ("rec_td_rate", REC, ("st", "receiving_tds"), ("st", "targets")),
     ("rec_pts_per_tgt", REC, ("st", "_recpts"), ("st", "targets")),
     ("racr", REC, ("st", "receiving_yards"), ("st", "receiving_air_yards")),
     ("targets_per_snap", REC, ("st", "targets"), ("sn", "offense_snaps")),
     ("drop_rate", REC, ("pc", "receiving_drop"), ("st", "targets")),
     ("ep_tgt_share", REC, ("ep", "rec_attempt"), ("ep", "rec_attempt_team")),
     ("ep_rec_eff", REC, ("ep", "rec_fantasy_points"), ("ep", "rec_fantasy_points_exp")),
     ("yds_per_car", ALL, ("st", "rushing_yards"), ("st", "carries")),
     ("rush_td_rate", ALL, ("st", "rushing_tds"), ("st", "carries")),
     ("rush_pts_per_car", ALL, ("st", "_rushpts"), ("st", "carries")),
     ("pts_per_opp", ALL, ("st", "fantasy_points_ppr"), ("st", "_opp")),
     ("opp_per_snap", ALL, ("st", "_opp"), ("sn", "offense_snaps")),
     ("pts_per_snap", ALL, ("st", "fantasy_points_ppr"), ("sn", "offense_snaps")),
     ("ybc_per_car", ALL, ("pr", "rushing_yards_before_contact"), ("pr", "carries")),
     ("yaco_per_car", ALL, ("pr", "rushing_yards_after_contact"), ("pr", "carries")),
     ("brk_per_car", ALL, ("pr", "rushing_broken_tackles"), ("pr", "carries")),
     ("ep_car_share", ALL, ("ep", "rush_attempt"), ("ep", "rush_attempt_team")),
     ("ep_xfp_share", ALL, ("ep", "total_fantasy_points_exp"), ("ep", "total_fantasy_points_exp_team")),
     ("ep_eff", ALL, ("ep", "total_fantasy_points"), ("ep", "total_fantasy_points_exp")),
     ("comp_pct", QB, ("st", "completions"), ("st", "attempts")),
     ("yds_per_att", QB, ("st", "passing_yards"), ("st", "attempts")),
     ("pass_td_rate", QB, ("st", "passing_tds"), ("st", "attempts")),
     ("int_rate", QB, ("st", "passing_interceptions"), ("st", "attempts")),
     ("air_per_att", QB, ("st", "passing_air_yards"), ("st", "attempts")),
     ("pacr", QB, ("st", "passing_yards"), ("st", "passing_air_yards")),
     ("sack_rate", QB, ("st", "sacks_suffered"), ("st", "_dropbacks")),
     ("pressure_rate", QB, ("pp", "times_pressured"), ("st", "_dropbacks")),
     ("bad_throw_rate", QB, ("pp", "passing_bad_throws"), ("st", "attempts")),
     ("pass_drop_rate", QB, ("pp", "passing_drops"), ("st", "attempts")),
     ("ep_pass_eff", QB, ("ep", "pass_fantasy_points"), ("ep", "pass_fantasy_points_exp")),
     ("ngs_pass_comp_rate", QB, ("np", "completions"), ("np", "attempts")),
     ("ngs_rush_avg_rush_yards", RB, ("nr", "rush_yards"), ("nr", "rush_attempts")),
     ("ngs_rush_rush_yards_over_expected_per_att", RB, ("nr", "rush_yards_over_expected"), ("nr", "rush_attempts")),
     ("ngs_rec_catch_rate", WT, ("nc", "receptions"), ("nc", "targets"))]
    + _wavg("st", QB, "passing_cpoe", "attempts")
    + _wavg("pc", REC, "receiving_rat", "targets", "st")
    + _wavg("np", QB, "avg_time_to_throw avg_intended_air_yards avg_air_yards_differential aggressiveness "
                      "avg_air_yards_to_sticks passer_rating expected_completion_percentage "
                      "completion_percentage_above_expectation avg_air_distance", "attempts")
    + _wavg("np", QB, "avg_completed_air_yards", "completions")
    + _wavg("nr", RB, "efficiency percent_attempts_gte_eight_defenders avg_time_to_los rush_pct_over_expected",
            "rush_attempts")
    + _wavg("nc", WT, "avg_cushion avg_separation avg_intended_air_yards percent_share_of_intended_air_yards",
            "targets")
    + _wavg("nc", WT, "avg_yac avg_expected_yac avg_yac_above_expectation", "receptions"))
# the champion's shrunk rates and its constants (design 3.3: `_shr` only where the champion uses a shrunk form)
SHRUNK = {"rec_pts_per_tgt": 15, "rush_pts_per_car": 20, "pts_per_opp": 20, "ybc_per_car": 60, "yaco_per_car": 60,
          "brk_per_car": 60}

# ---------------------------------------------------------------------------------------------- the field table
_MEAN_SPEC = [(tag, pos, f) for tag, pos, fields in MEANS for f in fields.split()]
FIELDS: list = []          # (tag, field): every per-game value the state keeps
_FI: dict = {}


def _field(tf):
    if tf not in _FI:
        _FI[tf] = len(FIELDS)
        FIELDS.append(tf)
    return _FI[tf]


def _n_key(num, den):
    """What a rate's denominator count depends on: the numerator's source (and a NULLABLE S1 numerator itself)."""
    nt, nf = num
    base = BASE.get(nf, nf)
    return nt, (base if nt == "st" and base in NULLABLE else None), den


def _n_name(key):
    nt, nb, (dt, df) = key
    lab = SRC[dt][1] + df.lstrip("_")
    if nt not in (dt, "st"):
        lab += "_w_" + SRC[nt][2]
    if nb:
        lab += "_w_" + nb
    return "p_den_" + lab


MEAN_IX = [(_field((tag, f)), "p_" + SRC[tag][1] + f, pos, f in NULLABLE and tag == "st") for tag, pos, f in _MEAN_SPEC]
KEYS: list = []            # distinct (numerator source, NULLABLE numerator, denominator)
RATE_IX = []               # (name, positions, num field ix, den field ix, key ix, K or None)
for _name, _pos, _num_tf, _den_tf in RATES:
    _k = _n_key(_num_tf, _den_tf)
    if _k not in KEYS:
        KEYS.append(_k)
    RATE_IX.append((_name, _pos, _field(_num_tf), _field(_den_tf), KEYS.index(_k), SHRUNK.get(_name)))
KEY_NAMES = [_n_name(k) for k in KEYS]
# per key: (numerator source tag, the NULLABLE numerator's field index or None, denominator field index)
KEY_IX = [(k[0], (RATE_IX[[r[4] for r in RATE_IX].index(j)][2] if k[1] else None), _FI[k[2]])
          for j, k in enumerate(KEYS)]
RATE_N = {f"p_{name}": KEY_NAMES[kj] for name, _p, _a, _b, kj, _k in RATE_IX}     # rate -> its count's base name
N_COLS = {f"p_{name}_{w}": f"{KEY_NAMES[kj]}_{w}_n" for name, _p, _a, _b, kj, _k in RATE_IX for w in WINDOWS}
NF, NR, NK, NT = len(FIELDS), len(RATE_IX), len(KEYS), len(TAGS)
_BY_TAG = {t: [(i, f) for i, (tg, f) in enumerate(FIELDS) if tg == t] for t in TAGS}
# decision 13: the other sources each quantity reads (S1 is published with the game by definition)
F_DEPS = [frozenset({tg} - {"st"}) for tg, _f in FIELDS]     # a product's weight is its own source's or S1's
R_DEPS = [F_DEPS[a] | F_DEPS[b] for _n, _p, a, b, _kj, _k in RATE_IX]
K_DEPS = [frozenset({nt} - {"st"}) | F_DEPS[di] | (F_DEPS[ni] if ni is not None else frozenset())
          for nt, ni, di in KEY_IX]
T_DEPS = [frozenset({t} - {"st"}) for t in TAGS]
_DECAY = [(w, 0.5 ** (1.0 / hl)) for w, hl in W_HALF]


def _vec(rec, others):
    """One played game: (field values, rate (num, den) pairs, shared denominator counts, source presence)."""
    v = [None] * NF
    recs = {"st": rec}
    recs.update(others)
    for t in TAGS:
        r = recs.get(t)
        if r is None:
            continue
        for i, f in _BY_TAG[t]:
            fn = DERIVED.get((t, f))
            v[i] = fn(r, recs) if fn else _num(r, f)
    rc = [None] * NR
    for j, (_n, _p, a, b, _kj, _k) in enumerate(RATE_IX):
        x, y = v[a], v[b]
        if x is not None and y is not None:
            rc[j] = (x, y)
    kc = [None] * NK
    for j, (nt, ni, di) in enumerate(KEY_IX):
        y = v[di]
        if y is not None and nt in recs and (ni is None or v[ni] is not None):
            kc[j] = y
    return v, rc, kc, tuple(recs.get(t) is not None for t in TAGS)


class _Acc:
    """Sums over a set of games: field sums and counts, rate numerators and denominators, shared denominator
    counts, source counts."""
    __slots__ = ("S", "C", "RN", "RD", "K", "T")

    def __init__(self):
        self.S, self.C = [0.0] * NF, [0] * NF
        self.RN, self.RD, self.K = [0.0] * NR, [0.0] * NR, [0.0] * NK
        self.T = [0] * NT

    def add(self, v, rc, kc, pres):
        S, C = self.S, self.C
        for i, x in enumerate(v):
            if x is not None:
                S[i] += x
                C[i] += 1
        for j, p in enumerate(rc):
            if p is not None:
                self.RN[j] += p[0]
                self.RD[j] += p[1]
        for j, y in enumerate(kc):
            if y is not None:
                self.K[j] += y
        for k, b in enumerate(pres):
            if b:
                self.T[k] += 1

    def merge(self, o):
        for a, b in ((self.S, o.S), (self.C, o.C), (self.RN, o.RN), (self.RD, o.RD), (self.K, o.K), (self.T, o.T)):
            for i, x in enumerate(b):
                a[i] += x


class _EW:
    """Exponentially weighted sums (the latest game weighs 1, a game n back d^n)."""
    __slots__ = ("d", "E", "W", "EN", "ED", "EK")

    def __init__(self, d):
        self.d = d
        self.E, self.W = [0.0] * NF, [0.0] * NF
        self.EN, self.ED, self.EK = [0.0] * NR, [0.0] * NR, [0.0] * NK

    def add(self, v, rc, kc, u=frozenset()):
        if u:
            return self._add_masked(v, rc, kc, u)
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
        EK = self.EK
        for j, y in enumerate(kc):
            EK[j] *= d
            if y is not None:
                EK[j] += y

    def _add_masked(self, v, rc, kc, u):
        """Decision 13: a game whose source `u` hasn't published is not one of that source's games: every value
        reading it neither decays nor adds."""
        d = self.d
        for i, x in enumerate(v):
            if F_DEPS[i] & u:
                continue
            self.E[i] *= d
            self.W[i] *= d
            if x is not None:
                self.E[i] += x
                self.W[i] += 1.0
        for j, p in enumerate(rc):
            if R_DEPS[j] & u:
                continue
            self.EN[j] *= d
            self.ED[j] *= d
            if p is not None:
                self.EN[j] += p[0]
                self.ED[j] += p[1]
        for j, y in enumerate(kc):
            if K_DEPS[j] & u:
                continue
            self.EK[j] *= d
            if y is not None:
                self.EK[j] += y


class _State:
    __slots__ = ("n", "last", "seasons", "ew", "recent", "past40", "teams", "qbs", "gids", "seen", "unpub")

    def __init__(self):
        self.n, self.last = 0, None
        self.seasons = {}
        self.ew = [_EW(d) for _w, d in _DECAY]
        self.recent = []      # last RECENT + UNPUB_SPARE ((v, rc, kc, pres), unpublished source tags)
        self.past40 = []      # last 40 ((season, week), own_model game dict)
        self.teams = {}       # (team, season) -> games
        self.qbs = {}         # (team, qb pid) -> [games, targets]
        self.gids, self.seen = set(), {}   # games in it; records of each other source read so far
        self.unpub = set()    # (source tag, game id): a game in it that source had not published (decision 13)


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
        g = _vec(rec, others)
        u = frozenset(t for t in OTHER if t not in others and not view.published(SRC[t][0], gid))
        st.unpub.update((t, gid) for t in u)
        s = int(rec["season"])
        acc = st.seasons.get(s)
        if acc is None:
            acc = st.seasons[s] = _Acc()
        acc.add(*g)
        for e in st.ew:
            e.add(*g[:3], u)
        st.recent.append((g, u))
        if len(st.recent) > RECENT + UNPUB_SPARE:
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


def _stale(view, st, games, lists) -> bool:
    """The state can't be extended to these visible records: fewer games than it holds (out of order), a different
    game history, a newly visible record of another source for a game already in it (a lagged source), or a game
    in it that a source had not published and now has (decision 13)."""
    n = len(games)
    if n < st.n or (st.n and games[st.n - 1] is not st.last):
        return True
    if st.unpub and any(view.published(SRC[t][0], gid) for t, gid in st.unpub):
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
    if st is None or _stale(view, st, games, lists):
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
        _v, rc, _kc, _p = _vec(r, others)
        a = acc.setdefault(r.get("position"), ([0.0] * NR, [0.0] * NR))
        for j, p in enumerate(rc):
            if p is not None:
                a[0][j] += p[0]
                a[1][j] += p[1]
    out = {pos: [(n / d if d > 0 else None) for n, d in zip(*a)] for pos, a in acc.items()}
    memo[key] = out
    return out


def _last_n(recent, n):
    """Decision 13: sums over each quantity's last n games among those where every source it reads is published."""
    acc = _Acc()
    S, C, RN, RD, K, T = acc.S, acc.C, acc.RN, acc.RD, acc.K, acc.T
    tf, tr, tk, tt = [0] * NF, [0] * NR, [0] * NK, [0] * NT
    for (v, rc, kc, pres), u in reversed(recent):
        for i, x in enumerate(v):
            if tf[i] < n and not F_DEPS[i] & u:
                tf[i] += 1
                if x is not None:
                    S[i] += x
                    C[i] += 1
        for j, p in enumerate(rc):
            if tr[j] < n and not R_DEPS[j] & u:
                tr[j] += 1
                if p is not None:
                    RN[j] += p[0]
                    RD[j] += p[1]
        for j, y in enumerate(kc):
            if tk[j] < n and not K_DEPS[j] & u:
                tk[j] += 1
                if y is not None:
                    K[j] += y
        for k, b in enumerate(pres):
            if tt[k] < n and not T_DEPS[k] & u:
                tt[k] += 1
                if b:
                    T[k] += 1
    return acc


def _windows(st, season):
    """{w: (S, C, RN, RD, K, T)} for the game windows."""
    out = {}
    rec = st.recent
    if any(u for _g, u in rec):
        for w, n in LAST:
            a = _last_n(rec, n)
            out[w] = (a.S, a.C, a.RN, a.RD, a.K, a.T)
    else:
        acc = _Acc()
        marks = dict((k, w) for w, k in LAST)
        for back in range(1, RECENT + 1):
            if back <= len(rec):
                acc.add(*rec[-back][0])
            if back in marks:
                out[marks[back]] = (list(acc.S), list(acc.C), list(acc.RN), list(acc.RD), list(acc.K), list(acc.T))
    empty = _Acc()
    car = _Acc()
    for s in range(season - CAREER_SEASONS + 1, season + 1):
        if s in st.seasons:
            car.merge(st.seasons[s])
    for w, a in (("s", st.seasons.get(season, empty)), ("ps", st.seasons.get(season - 1, empty)), ("c", car)):
        out[w] = (a.S, a.C, a.RN, a.RD, a.K, a.T)
    return out


def _level_form(st, season, pos) -> dict:
    past = st.past40
    prior = OM.PRIOR_PPG.get(pos, 4.0) * OM.r4("PRIOR_PPG", pos)  # scale 1.0 unless R4 lists one, as own_model
    # this row's position's values (own_model.r4: today's constants unless DERIVED_R4), as the champion's om_* fields
    PREV_W, SHRINK_K = OM.r4("PREV_W", pos), OM.r4("SHRINK_K", pos)
    cur = [g for (s, _), g in past if s == season]
    prev = [g for (s, _), g in past if s == season - 1]
    sc, sp = sum(g["pts"] for g in cur), sum(g["pts"] for g in prev)
    ne = len(cur) + PREV_W * len(prev)
    out = {}
    for name, k in (("p_lvl_shr", SHRINK_K), ("p_lvl_shr_k1", 1.0), ("p_lvl_shr_k0", 0.0)):
        out[name] = (sc + PREV_W * sp + k * prior) / (ne + k) if ne + k > 0 else None
    shr = out["p_lvl_shr"]
    r16 = past[-16:]
    wts = [1.0 if s == season else PREV_W for (s, _), _g in r16]
    for hl in OM.FORM_HL:
        out[f"p_form_ewp{hl}"] = OM._ew([g["pts"] for _, g in r16], hl, wts, prior, 1.0)
        out[f"p_form_ewt{hl}"] = OM._ew([g["tgt"] for _, g in r16], hl, wts, 0.0, 1.0)
        out[f"p_form_ewc{hl}"] = OM._ew([g["car"] for _, g in r16], hl, wts, 0.0, 1.0)
    l2 = [g["pts"] for _, g in past[-2:]]
    out["p_form_dev2"] = (sum(l2) / len(l2) - shr) if l2 else None
    o_all = [g["tgt"] + g["car"] for _, g in r16]
    out["p_form_odev2"] = (sum(o_all[-2:]) / len(o_all[-2:]) - sum(o_all) / len(o_all)) if o_all else None
    out["p_form_hot"] = float(sum((1 if g["pts"] > shr else -1) for _, g in past[-3:])) if past else None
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
               + ["p_lvl_" + k for k in ("pl", "car", "o16", "ppo", "rel", "pl_rel")]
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


TEAM_NAMES = ["p_gwt", "p_gwt_s", "p_gwq", "p_wq_tgt"]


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
    for j, (name, _pos, _a, _b, _kj, k) in enumerate(RATE_IX):
        pr = prior[j] if prior and k else None
        sums = [(w, win[w][2][j], win[w][3][j]) for w in W_GAMES] + [(w, e.EN[j], e.ED[j]) for w, e in ew]
        for w, num, den in sums:
            out[f"p_{name}_{w}"] = num / den if den > 0 else None
            if k:
                out[f"p_{name}_{w}_shr"] = (num + k * pr) / (den + k) if pr is not None and den + k > 0 else None
    for j, base in enumerate(KEY_NAMES):
        for w in W_GAMES:
            out[f"{base}_{w}_n"] = win[w][4][j]
        for w, e in ew:
            out[f"{base}_{w}_n"] = e.EK[j]
    for k, t in enumerate(TAGS):
        for w in W_GAMES:
            out[f"p_{SRC[t][2]}_{w}_n"] = win[w][5][k]
    out["p_gwt"] = sum(n for (t, _s), n in st.teams.items() if t == team)
    out["p_gwt_s"] = st.teams.get((team, season), 0)
    qb = _expected_qb(view, team) if team else None
    q = st.qbs.get((team, qb)) if qb else None
    out["p_gwq"] = q[0] if q else 0
    out["p_wq_tgt"] = q[1] / q[0] if q else None
    out.update(_level_form(st, season, pos))
    out.update(_profile(view, row))
    view.memo[("fsg_player", "row")] = (key, out)
    return out


# ---------------------------------------------------------------------------------------------- registration
def _columns():
    """{positions (tuple, ALL's order): (column names, source tags)} for the windowed columns, each column at
    the positions where its sources publish."""
    by: dict = {}

    def put(pos, names, tags):
        key = tuple(p for p in ALL if p in pos)
        cur = by.setdefault(key, ([], {"st"}))
        cur[0].extend(names)
        cur[1].update(tags)
    for _i, base, pos, own_n in MEAN_IX:
        put(pos, [f"{base}_{w}" for w in WINDOWS] + ([f"{base}_{w}_n" for w in W_GAMES] if own_n else []),
            {FIELDS[_i][0]})
    for name, pos, a, b, _kj, k in RATE_IX:
        put(pos, [f"p_{name}_{w}{x}" for w in WINDOWS for x in ("", "_shr") if k or not x],
            {FIELDS[a][0], FIELDS[b][0]})
    for j, base in enumerate(KEY_NAMES):
        pos = {p for _n, ps, _a, _b, kj, _k in RATE_IX if kj == j for p in ps}
        put(pos, [f"{base}_{w}_n" for w in WINDOWS], {KEYS[j][0], KEYS[j][2][0]})
    for t in TAGS:
        put(SRC[t][4], [f"p_{SRC[t][2]}_{w}_n" for w in W_GAMES], {t})
    return by


def _register(names, positions, sources, classes):
    names = list(names)

    def fn(view, row, _names=names):
        out = _row(view, row)
        return {n: out.get(n) for n in _names}
    FS.feature(GROUP, names, positions=positions, sources=sources, classes=classes)(fn)


def _src_classes(tags):
    tags = sorted(tags, key=TAGS.index)
    return [SRC[t][0] for t in tags], sorted({SRC[t][3] for t in tags})


for _pos, (_names, _tags) in _columns().items():
    _register(_names, _pos, *_src_classes(_tags))
_register(TEAM_NAMES[:2], ALL, ["player_stats"], ["game"])
_register(TEAM_NAMES[2:], REC, ["player_stats"], ["game"])
_register(LEVEL_NAMES, ALL, ["player_stats"], ["game"])
_register(["p_lvl_top", "p_lvl_hiue"], tuple(p for p in REC if p in OM.LEVEL_TOP and p in OM.HIUE), ["player_stats"],
          ["game"])   # own_model has no QB thresholds: 0 on every QB row
_register([n for n in PROFILE_NAMES if n != "p_cmb_bench"], ALL, ["bio", "draft", "combine"], ["static"])
_register(["p_cmb_bench"], REC, ["combine"], ["static"])   # QBs don't bench at the combine (null on every QB row)
FS.describe_group(GROUP, job=4, windows=list(WINDOWS), means=len(MEAN_IX), rates=len(RATE_IX), counts=len(KEYS),
                  career_seasons=CAREER_SEASONS, prefix=PREFIX)
