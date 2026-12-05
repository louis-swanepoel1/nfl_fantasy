"""fsg/scheme.py: defensive scheme, play callers, coverage splits, route share, FTN charting and personnel
(design: reports/foundation_design.md section 2, 3.3-3.5; job 7 of section 7). Facts: scripts/fs_facts_scheme.py.

Groups and what a row gets:
  scheme_def     (tw, d_*; a player's row reads them as his opponent's o_*)
                 d_man_ps, d_sh1_ps (+ d_man_ps_n): the defense's last season, z-scored within that season;
                 d_cov_<shell>_ps, d_pt_blitz/rush4/boxl/boxh_ps, d_pers_nickel/dime_ps: last season's shares minus
                 that season's league share (participation);
                 d_dpc_id, d_dpc_games, d_dpc_career_g, d_dpc_new, d_dpc_moved, d_dpc_same_ps: the defensive play caller;
                 d_dpc_man, d_dpc_sh1 (z), d_dpc_blitz, d_dpc_cov_<shell> (minus league), d_dpc_man_n: his career rates
                 before this season across teams (participation), recency-weighted (half-life 16 games), shrunk to
                 the league; d_dpc_pass_allowed_ypa/deep/cpoe: the same from play-by-play, earlier games included;
                 d_ftn_blitz/rush4/boxl/boxh_{l4,s,ps} (+ d_ftn_db_{l4,s}_n): FTN charting minus the league;
                 d_man_prior, d_sh1_prior: the walk-forward blend (decision 6); d_man_est, d_sh1_est: the
                 walk-forward in-season estimate (decision 7); d_man_best: the estimate only when it beat the
                 prior out of sample on the seasons before the row's, else the prior; d_sh1_best: the prior
                 (decision 7b); d_man_src: where d_man_best comes from (decision 8)
  scheme_off     (tw, t_*) t_opc_id, t_opc_games, t_opc_new, t_opc_moved: the offensive play caller;
                 t_ftn_pa/screen/oop (per dropback), t_ftn_motion/rpo/nohuddle/shotgun (per play) at l4, s, ps minus
                 the league (+ t_ftn_plays_s_n); t_pers_11/12/21/13/10_ps: last season's personnel shares minus the
                 league's
  scheme_player  (pw) receivers (RB, WR, TE): p_ppt_man_d, p_ppt_zone_d, p_ppt_sh1_d, p_ppt_sh2_d, p_cov_n_man,
                 p_cov_n_zone, p_tps_man_d, p_tps_zone_d (coverage splits, decision 9); p_route_deep/short/in/out_
                 {ps,c} (+ p_route_c_n): targeted-route mix minus the league's; p_rsh_ps, p_rsh_c, p_tprr_ps,
                 p_tprr_c (+ p_rsh_ps_n): route share and targets per route-snap; p_ftn_catchable/contested/created/
                 drop_{s,ps} (+ p_ftn_tgt_{s,ps}_n) minus the league. QB: p_qbcov_ypa_man_d, p_qbcov_ypa_zone_d,
                 p_qbcov_sack_blitz_d, p_qbcov_n_man, p_qbcov_n_zone
  scheme_oracle  (tw, usable = false) d_oo_man_s, d_oo_man_l3, d_oo_man_l6, d_oo_man_h4, d_oo_man_n, d_oo_sh1_s,
                 d_oo_sh1_l3: what in-season labels would give if published weekly (the design's oo_ columns; only
                 for the diagnostic and the estimate's quality report). The store refuses them in a matrix
  interactions   x_cov_edge, x_cov_edge_tps, x_sh_edge, x_qb_cov (over o_man_best / o_sh1_best)

Decisions (the simplest reading where the design left a choice):
 1. Same-season league. Man and single-high rates (the labels whose level moved between seasons) are z-scores:
    (rate - the season's pooled league rate) / the SD of that season's team rates. Every other rate is the rate
    minus the same season's league rate (to date for in-season windows: the league over the same visible weeks).
    Route share and targets per route-snap are kept raw (not a supplier label).
 2. "Measured this season" columns are not stored: participation is known only after its season (fs_facts_scheme
    decision 4), so they would be null on every row, in the backtest and live (empty by construction). The code
    path stays: `measured_this_season` reads the view and feeds d_man_src = 0, which no row ever gets until a
    season is published in season. The oracle group holds those windows, flagged unusable.
 3. Windows: l4 = the team's last 4 games of this season with data; s = season to date; ps = last season; c = every
    earlier season (2018 on). In-season windows use only this season (no carry-over across seasons).
 4. FTN lag: a record of week w is visible to week w + 1 (known = (s, w)); a row whose game is on a Thursday or
    within 3 days of the previous week's last game also drops week w - 1 (blitz.py's rule; the weekday and dates
    are the schedule's, else kickoff - 6 h).
 5. The play caller of the row's game is the list's record for that game (visible from kickoff - 24 h); without
    one, the team's last visible game's caller (the owner's fallback). Career = his games calling any defense
    in earlier seasons (participation) and, for play-by-play rates, also this season's earlier games with this
    team. `d_dpc_new` = he called none of this team's games in earlier seasons; `d_dpc_moved` = his latest earlier
    season's play-calling job was another team's; `d_dpc_same_ps` = he called at least half of this team's games
    last season. The id is crc32(name) mod 10^6 (a category for partial pooling).
 6. d_man_prior (and d_sh1_prior): least squares without intercept of a defense-season's z rate on (last season's
    z if the same caller, last season's z if a different caller, the caller's career z), fitted on defense-seasons
    of earlier seasons only (2019 on; each with its modal caller). With no earlier season to fit (rows of 2019,
    history only) the unfitted carry rule: last season's z under the same caller, else his career z, else 0.
 7. d_man_est (and d_sh1_est): ridge least squares (closed form, inputs standardised, lambda RIDGE) of a defense's
    season-to-date z rate before week w (participation of earlier seasons, the oracle's definition) on the prior
    and live season-to-date inputs: play-by-play allowed (deep, behind-the-line and middle target rates,
    completion over expected, YAC per catch, sack, scramble and interception rates, yards per attempt, EPA per
    dropback), PFR blitzes per dropback (when the facts have pfr_def), and from 2022 FTN blitz, four-man rush and
    box rates; each a deviation from the league to date shrunk by EST_K dropbacks. Fitted on every defense-week
    of earlier seasons with EST_MIN_LAB labelled plays to date; FTN inputs only when the training seasons have
    FTN (2023 on), else the model without them. Null in Week 1 (no game yet) and without a fit. PFR blitzes count
    dropbacks only over the team-weeks PFR has (live, its newest week can be missing).
 7b. Which is "best". The estimate shows no measured gain and is selection-sensitive (see the group's
    estimate_quality metadata at the end of this file), so: d_sh1_best is the prior (the single-high estimate
    lost to it out of sample at every setting tried); d_man_best is the estimate only when it beats the prior
    walk-forward on the seasons before the row's (`walk_forward`, `est_wins`: pooled squared error against the
    season-to-date z over every earlier season with an estimate, each season's estimate fitted on the seasons
    before it; never the row's season), else the prior. Both estimate and prior columns stay stored.
 8. d_man_src: 0 measured this season (decision 2: never so far), 1 d_man_best is the estimate (7b), 2 carried
    from the team's last season under the same caller, 3 the caller's own history (a new or moved caller),
    5 the team's last season under a different caller without history of his own, 4 the league (nothing).
 9. Coverage splits (from every participation season before the row's): each labelled target's PPR points minus
    the league's mean for that coverage type in that season (so a season's label shift cancels); the split is the
    mean residual against man (zone) minus his mean labelled residual, times n / (n + SPLIT_K) (30 targets): 0
    for a player without labelled targets, with p_cov_n_* = 0. Shells the same over shell-labelled targets.
    Targets per route-snap: his targets against man minus what his overall rate would give on those routes scaled
    by the league's man/overall ratio of that season, per route, shrunk by TPS_K route-snaps. QB: yards per
    attempt against man and zone the same way (QB_K attempts); sack rate against 5+ rushers minus his overall,
    each against the league's of that season. The QB columns are on the QB's own row (not his receivers': the
    expected QB is another group's).
10. Not built here, to avoid duplicate columns: o_def_by_depth/loc/slot (job 6 builds what a defense allows by
    depth and location) and x_cov_edge_share (needs the player group's target share: a formula for job 10).
Standard library only.
"""
import math
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import features_store as FS  # noqa: E402

PREFIXES = ("d_man_", "d_sh1_", "d_cov_", "d_dpc_", "d_pt_", "d_ftn_", "d_pers_", "d_oo_", "t_opc_", "t_ftn_",
            "t_pers_", "p_ppt_", "p_tps_", "p_cov_", "p_route_", "p_rsh_", "p_tprr_", "p_ftn_", "p_qbcov_", "x_")
SHELLS = ("c0", "c1", "c2", "c3", "c4", "c6", "c2man")
FIRST_PART = 2018
FIRST_PRIOR_TARGET = 2019
HL_CALLER = 16.0
CALLER_K = 200.0          # labelled plays of league evidence in a caller's career rate
PASS_K = 300.0            # dropbacks of league evidence in a caller's play-by-play rates
SPLIT_K, TPS_K, QB_K = 30.0, 150.0, 100.0
EST_K = 100.0
EST_MIN_LAB = 40
RIDGE = 100.0
FTN_MIN_SEASONS = 2
RECV = ("RB", "WR", "TE")
DEF_SRC = ["scheme_part_def", "scheme_pbp_def", "scheme_ftn_def", "callers", "schedule", "pfr_def"]


# ---------------------------------------------------------------------------------------------- small helpers
def _r(a, b):
    return a / b if b else None


def _sub(a, b):
    return None if a is None or b is None else a - b


def cid(name):
    return zlib.crc32(name.encode()) % 1_000_000 if name else None


def _pstdev(xs):
    if len(xs) < 2:
        return None
    m = sum(xs) / len(xs)
    v = sum((x - m) ** 2 for x in xs) / len(xs)
    return math.sqrt(v) if v > 0 else None


def _memo(view, key, fn):
    m = view.memo
    if key not in m:
        m[key] = fn()
    return m[key]


def _season_recs(view, source, season):
    """Visible records of a source for one season, grouped by team: {team: [records, by week]}."""
    def build():
        out = {}
        for r in view.records(source):
            if r["season"] == season:
                out.setdefault(r["team"], []).append(r)
        for v in out.values():
            v.sort(key=lambda r: r["week"])
        return out
    # complete for any view of a later season; for the view's own season keyed by its week (visible to date)
    tag = None if season < view.season else view.week
    return _memo(view, ("scheme", "recs", source, season, tag), build)


def _sum(recs, k):
    return sum(r.get(k, 0) for r in recs)


# ---------------------------------------------------------------------------------------------- participation seasons
def part_season(view, s):
    """League and team rates of a completed participation season s (< the view's season), or None."""
    if s >= view.season or s < FIRST_PART:
        return None

    def build():
        by = _season_recs(view, "scheme_part_def", s)
        if not by:
            return None
        tot = {}
        team = {}
        for t, rs in by.items():
            c = {}
            for r in rs:
                for k, v in r.items():
                    if isinstance(v, (int, float)) and k not in ("week", "season"):
                        c[k] = c.get(k, 0) + v
            team[t] = c
            for k, v in c.items():
                tot[k] = tot.get(k, 0) + v
        L = {"man": _r(tot.get("man", 0), tot.get("lab", 0)), "sh1": _r(tot.get("sh1", 0), tot.get("sh_n", 0))}
        for sh in SHELLS:
            L[sh] = _r(tot.get(sh, 0), tot.get("sh_n", 0))
        for k, d in (("blitz", "rush_n"), ("rush4", "rush_n"), ("box_l", "box_n"), ("box_h", "box_n"),
                     ("nickel", "pers_n"), ("dime", "pers_n")):
            L[k] = _r(tot.get(k, 0), tot.get(d, 0))
        sd = {}
        for k, d in (("man", "lab"), ("sh1", "sh_n")):
            sd[k] = _pstdev([c[k] / c[d] for c in team.values() if c.get(d)])
        off = {}
        otot = {}
        for t, rs in _season_recs(view, "scheme_part_off", s).items():
            c = {}
            for r in rs:
                for k in ("pers_n", "p11", "p12", "p21", "p13", "p10", "db"):
                    c[k] = c.get(k, 0) + r.get(k, 0)
            off[t] = c
            for k, v in c.items():
                otot[k] = otot.get(k, 0) + v
        for g in ("11", "12", "21", "13", "10"):
            L["p" + g] = _r(otot.get("p" + g, 0), otot.get("pers_n", 0))
        return {"team": team, "L": L, "sd": sd, "off": off}
    return _memo(view, ("scheme", "part_season", s), build)


def _z(c, k, d, P):
    if P is None or not c or not c.get(d) or P["L"].get(k) is None or not P["sd"].get(k):
        return None
    return (c.get(k, 0) / c[d] - P["L"][k]) / P["sd"][k]


def _dev(c, k, d, P):
    if P is None or not c or not c.get(d) or P["L"].get(k) is None:
        return None
    return c.get(k, 0) / c[d] - P["L"][k]


def measured_this_season(view, team):
    """Decision 2: this season's participation records the view can see (none, until a season is published in
    season). Feeds d_man_src = 0."""
    return [r for r in view.records("scheme_part_def", "team", team) if r["season"] == view.season]


# ---------------------------------------------------------------------------------------------- play callers
def caller_of(view, team, game_id, kind="dpc"):
    """The play caller of this game (decision 5): the list's record for it, else the team's last visible game's."""
    rs = view.records("callers", "team", team)
    for r in reversed(rs):
        if r["game_id"] == game_id and r.get(kind):
            return r[kind]
    for r in reversed(rs):
        if r["game_id"] != game_id and (r["season"], r["week"]) < (view.season, view.week) and r.get(kind):
            return r[kind]
    return None


def _caller_index(view, S, kind):
    """{caller: [(season, week, team, game_id)] sorted} for seasons < S, and {(season, team): modal caller}."""
    def build():
        games, cnt = {}, {}
        for r in view.records("callers"):
            if r["season"] >= S or not r.get(kind):
                continue
            games.setdefault(r[kind], []).append((r["season"], r["week"], r["team"], r["game_id"]))
            c = cnt.setdefault((r["season"], r["team"]), {})
            c[r[kind]] = c.get(r[kind], 0) + 1
        for v in games.values():
            v.sort()
        modal = {k: max(sorted(c), key=lambda n: c[n]) for k, c in cnt.items()}
        share = {k: {n: x / sum(c.values()) for n, x in c.items()} for k, c in cnt.items()}
        return {"games": games, "modal": modal, "share": share}
    return _memo(view, ("scheme", "callers", S, kind), build)


def caller_meta(view, team, name, kind="dpc"):
    """{id, games (this team, before this game), career_g, new, moved, same_ps} for a caller."""
    if not name:
        return {"id": None, "games": None, "career_g": None, "new": None, "moved": None, "same_ps": None}
    S = view.season
    idx = _caller_index(view, S, kind)
    past = idx["games"].get(name, [])
    this_season = [r for r in view.records("callers", "team", team)
                   if r["season"] == S and r.get(kind) == name and (r["season"], r["week"]) < (S, view.week)]
    games_team = sum(1 for g in past if g[2] == team) + len(this_season)
    career = len(past) + len(this_season)
    last = past[-1] if past else None
    moved = int(last is not None and last[2] != team)
    same = idx["share"].get((S - 1, team), {}).get(name, 0.0) >= 0.5
    return {"id": cid(name), "games": games_team, "career_g": career,
            "new": int(not any(g[2] == team for g in past)), "moved": moved, "same_ps": int(same)}


def caller_career(view, name, S):
    """His participation rates before season S (decision 5): z man, z sh1, blitz and shells minus the league;
    recency-weighted by game (half-life HL_CALLER), shrunk by CALLER_K labelled plays."""
    def build():
        games = _caller_index(view, S, "dpc")["games"].get(name, [])
        rows = []
        for s, w, t, gid in games:
            P = part_season(view, s)
            if P is None:
                continue
            rec = next((r for r in _season_recs(view, "scheme_part_def", s).get(t, ()) if r["game_id"] == gid), None)
            if rec is not None:
                rows.append((P, rec))
        n = len(rows)
        acc = {}
        for i, (P, r) in enumerate(rows):
            wt = 0.5 ** ((n - 1 - i) / HL_CALLER)
            for k, d, mode in (("man", "lab", "z"), ("sh1", "sh_n", "z"), ("blitz", "rush_n", "d")) + \
                    tuple((sh, "sh_n", "d") for sh in SHELLS):
                L, sd = P["L"].get(k), P["sd"].get(k) if mode == "z" else 1.0
                if L is None or not sd or not r.get(d):
                    continue
                a = acc.setdefault(k, [0.0, 0.0])
                a[0] += wt * (r.get(k, 0) - L * r[d]) / sd
                a[1] += wt * r[d]
        out = {k: a[0] / (a[1] + CALLER_K) for k, a in acc.items()}
        out["n"] = acc.get("man", [0, 0])[1]
        return out
    return _memo(view, ("scheme", "career", name, S), build)


# ---------------------------------------------------------------------------------------------- play-by-play allowed
PBP_RATES = (("deep", "deep", "ay_n"), ("beh", "beh", "ay_n"), ("mid", "mid", "loc_n"), ("cpoe", None, "cp_n"),
             ("yac", "yac", "yac_n"), ("sack", "sack", "db"), ("scr", "scr", "db"), ("int", "int", "att"),
             ("ypa", "yds", "att"), ("epa", "epa", "epa_n"))


def _pbp_num(c, name, num):
    return c.get("cp_cmp", 0) - c.get("cp", 0) if name == "cpoe" else c.get(num, 0)


def pbp_league(view, s, upto):
    """League pooled play-by-play rates over season s weeks < upto (to date)."""
    def build():
        tot = {}
        for rs in _season_recs(view, "scheme_pbp_def", s).values():
            for r in rs:
                if r["week"] < upto:
                    for k, v in r.items():
                        if isinstance(v, (int, float)) and k not in ("week", "season"):
                            tot[k] = tot.get(k, 0) + v
        return {name: _r(_pbp_num(tot, name, num), tot.get(den, 0)) for name, num, den in PBP_RATES}
    return _memo(view, ("scheme", "pbpL", s, upto), build)


def pbp_devs(view, team, s, upto, k=EST_K):
    """{rate: shrunk deviation from the league to date} for a defense's season-to-date play-by-play, and its db."""
    L = pbp_league(view, s, upto)
    rs = [r for r in _season_recs(view, "scheme_pbp_def", s).get(team, ()) if r["week"] < upto]
    c = {}
    for r in rs:
        for kk, v in r.items():
            if isinstance(v, (int, float)):
                c[kk] = c.get(kk, 0) + v
    out = {}
    for name, num, den in PBP_RATES:
        n = c.get(den, 0)
        if not n or L[name] is None:
            out[name] = 0.0
            continue
        out[name] = (_pbp_num(c, name, num) / n - L[name]) * n / (n + k)
    return out, c.get("db", 0)


def _pfr_weeks(view, s):
    """{team: {week: PFR blitzes (sum of defenders' times blitzed)}} for season s, visible to date."""
    def build():
        out = {}
        for r in view.records("pfr_def"):
            if r.get("season") == s and r.get("team") and r.get("week") is not None:
                d = out.setdefault(r["team"], {})
                d[r["week"]] = d.get(r["week"], 0) + (r.get("def_times_blitzed") or 0)
        return out
    return _memo(view, ("scheme", "pfr", s, None if s < view.season else view.week), build)


def _pfr_pairs(view, team, s, upto, W):
    """(PFR blitzes, play-by-play dropbacks) over a team's weeks < upto that PFR has: live, PFR's newest week can
    be missing, and its dropbacks must not count against it (team and league alike)."""
    have = W.get(team, {})
    k = n = 0
    for r in _season_recs(view, "scheme_pbp_def", s).get(team, ()):
        if r["week"] < upto and r["week"] in have:
            k += have[r["week"]]
            n += r.get("db", 0)
    return k, n


def pfr_blitz_dev(view, team, s, upto):
    """PFR blitzes per dropback minus the league's, to date, shrunk by EST_K dropbacks; 0 without pfr_def facts.
    Dropbacks count only over the team-weeks PFR has (`_pfr_pairs`)."""
    W = _pfr_weeks(view, s)
    if not W:
        return 0.0
    tag = None if s < view.season else view.week

    def league():
        k = n = 0
        for t in _season_recs(view, "scheme_pbp_def", s):
            a, b = _pfr_pairs(view, t, s, upto, W)
            k, n = k + a, n + b
        return _r(k, n)
    L = _memo(view, ("scheme", "pfrL", s, upto, tag), league)
    k, db = _pfr_pairs(view, team, s, upto, W)
    if L is None or not db:
        return 0.0
    return (k / db - L) * db / (db + EST_K)


# ---------------------------------------------------------------------------------------------- FTN
def short_week(view, game_id, s, w):
    """Decision 4: a Thursday game or one within 3 days of the previous week's last game."""
    import datetime as dt

    def local(ko):
        return (dt.datetime.strptime(ko, "%Y-%m-%dT%H:%M:%SZ") - dt.timedelta(hours=6)).date()
    g = view.game(game_id) if game_id else None
    if g is None:
        return False
    if g.get("weekday"):
        if g["weekday"] == "Thursday":
            return True
    elif local(g["kickoff_utc"]).weekday() == 3:
        return True

    def prev_last():
        ds = [local(r["kickoff_utc"]) for r in view.records("schedule") if r["season"] == s and r["week"] == w - 1]
        return max(ds) if ds else None
    last = _memo(view, ("scheme", "prevlast", s, w), prev_last)
    return last is not None and (local(g["kickoff_utc"]) - last).days <= 3


def ftn_upto(view, row):
    """The week FTN windows stop before: the row's week, or one earlier on a short week (decision 4)."""
    return view.week - 1 if short_week(view, row.get("game_id"), view.season, view.week) else view.week


FTN_DEF = (("blitz", "blitz", "db"), ("rush4", "rush4", "db"), ("boxl", "box_l", "box_n"), ("boxh", "box_h", "box_n"))
FTN_OFF = (("pa", "pa", "db"), ("screen", "screen", "db"), ("oop", "oop", "db"), ("motion", "motion", "plays"),
           ("rpo", "rpo", "plays"), ("nohuddle", "nohuddle", "plays"), ("shotgun", "shotgun", "plays"))
FTN_REC = (("catchable", "catchable", "tgt"), ("contested", "contested", "tgt"), ("created", "created", "tgt"),
           ("drop", "drop", "catchable"))


def _pool(recs):
    c = {}
    for r in recs:
        for k, v in r.items():
            if isinstance(v, (int, float)) and k not in ("week", "season"):
                c[k] = c.get(k, 0) + v
    return c


def ftn_league(view, source, s, upto):
    def build():
        if source == "scheme_ftn_player":
            rs = [r for r in view.records(source) if r["season"] == s and r["week"] < upto]
        else:
            rs = [r for v in _season_recs(view, source, s).values() for r in v if r["week"] < upto]
        return _pool(rs) if rs else None
    return _memo(view, ("scheme", "ftnL", source, s, upto), build)


def ftn_windows(view, source, recs, spec, s, upto, prefix):
    """{prefix_<name>_<l4|s>: rate minus league to date} over a team's (or player's) records of season s."""
    out = {}
    L = ftn_league(view, source, s, upto)
    cur = [r for r in recs if r["season"] == s and r["week"] < upto]
    for win, rs in (("l4", cur[-4:]), ("s", cur)):
        c = _pool(rs)
        for name, num, den in spec:
            v = _r(c.get(num, 0), c.get(den, 0))
            lv = _r(L.get(num, 0), L.get(den, 0)) if L else None
            out[f"{prefix}{name}_{win}"] = _sub(v, lv)
    Lp = ftn_league(view, source, s - 1, 99)
    c = _pool([r for r in recs if r["season"] == s - 1])
    for name, num, den in spec:
        lv = _r(Lp.get(num, 0), Lp.get(den, 0)) if Lp else None
        out[f"{prefix}{name}_ps"] = _sub(_r(c.get(num, 0), c.get(den, 0)), lv)
    return out, cur


# ---------------------------------------------------------------------------------------------- prior (decision 6)
def _prior_x(view, S, team, name, kind):
    """(ps z if same caller, ps z if not, career z) for a defense at the start of season S under caller `name`."""
    P = part_season(view, S - 1)
    c = P["team"].get(team) if P else None
    d = "lab" if kind == "man" else "sh_n"
    ps = _z(c, kind, d, P)
    same = _caller_index(view, S, "dpc")["share"].get((S - 1, team), {}).get(name, 0.0) >= 0.5 if name else False
    car = caller_career(view, name, S).get(kind) if name else None
    has_car = bool(name) and caller_career(view, name, S).get("n", 0) > 0
    return (ps if (ps is not None and same) else 0.0, ps if (ps is not None and not same) else 0.0,
            car if has_car and car is not None else 0.0), ps, same, has_car


def _solve(A, b):
    n = len(b)
    M = [list(A[i]) + [b[i]] for i in range(n)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(M[r][i]))
        if abs(M[p][i]) < 1e-12:
            return None
        M[i], M[p] = M[p], M[i]
        for r in range(n):
            if r != i:
                f = M[r][i] / M[i][i]
                for c in range(i, n + 1):
                    M[r][c] -= f * M[i][c]
    return [M[i][n] / M[i][i] for i in range(n)]


def ols(X, y, ridge=0.0, intercept=False):
    """Closed-form least squares (normal equations, Gauss-Jordan), optional ridge on standardised inputs.
    Returns a predictor fn(x) -> value, or None when the system is singular or empty."""
    if not X:
        return None
    k = len(X[0])
    if ridge:
        mu = [sum(x[j] for x in X) / len(X) for j in range(k)]
        sd = [(_pstdev([x[j] for x in X]) or 1.0) for j in range(k)]
        Z = [[(x[j] - mu[j]) / sd[j] for j in range(k)] for x in X]
    else:
        mu, sd, Z = [0.0] * k, [1.0] * k, [list(x) for x in X]
    if intercept:
        Z = [[1.0] + z for z in Z]
    m = len(Z[0])
    A = [[sum(z[i] * z[j] for z in Z) for j in range(m)] for i in range(m)]
    for i in range(1 if intercept else 0, m):
        A[i][i] += ridge
    b = [sum(z[i] * t for z, t in zip(Z, y)) for i in range(m)]
    beta = _solve(A, b)
    if beta is None:
        return None

    def f(x):
        z = [(x[j] - mu[j]) / sd[j] for j in range(k)]
        if intercept:
            z = [1.0] + z
        return sum(a * b for a, b in zip(beta, z))
    f.beta = beta
    return f


def prior_fit(view, S, kind):
    """The prior's coefficients for season S, fitted on defense-seasons FIRST_PRIOR_TARGET..S-1 (decision 6)."""
    def build():
        X, y = [], []
        for s in range(FIRST_PRIOR_TARGET, S):
            P = part_season(view, s)
            if P is None or part_season(view, s - 1) is None:
                continue
            modal = _caller_index(view, s + 1, "dpc")["modal"]
            for team, c in P["team"].items():
                t = _z(c, kind, "lab" if kind == "man" else "sh_n", P)
                if t is None:
                    continue
                x = _prior_x(view, s, team, modal.get((s, team)), kind)[0]
                X.append(x)
                y.append(t)
        f = ols(X, y) if len(X) >= 10 else None
        return f.beta if f else None
    return _memo(view, ("scheme", "prior_fit", S, kind), build)


def prior_value(view, S, team, name, kind):
    x, ps, same, has_car = _prior_x(view, S, team, name, kind)
    beta = prior_fit(view, S, kind)
    if beta is None:   # the unfitted carry rule
        v = ps if (ps is not None and same) else x[2] if has_car else 0.0
    else:
        v = sum(a * b for a, b in zip(beta, x))
    src = 2 if (ps is not None and same) else 3 if has_car else 5 if ps is not None else 4
    return v, src


# ---------------------------------------------------------------------------------------------- estimate (decision 7)
def todate_z(view, s, upto, team, kind):
    """The oracle's definition: a defense's season-to-date z rate before week `upto` (participation, or the
    oracle source for the view's own season), against the league to date. (z, labelled plays) or (None, n)."""
    src = "scheme_oracle_def" if s == view.season else "scheme_part_def"
    num, den = ("man", "lab") if kind == "man" else ("sh1", "sh_n")

    def league():
        rates, tot = [], [0, 0]
        for rs in _season_recs(view, src, s).values():
            c = _pool([r for r in rs if r["week"] < upto])
            if c.get(den):
                rates.append(c.get(num, 0) / c[den])
                tot[0] += c.get(num, 0)
                tot[1] += c[den]
        return (_r(tot[0], tot[1]), _pstdev(rates))
    L, sd = _memo(view, ("scheme", "todateL", src, s, upto, kind), league)
    rs = [r for r in _season_recs(view, src, s).get(team, ()) if r["week"] < upto]
    return rs, L, sd


def _zwin(rs, L, sd, kind, weights=None):
    num, den = ("man", "lab") if kind == "man" else ("sh1", "sh_n")
    if L is None or not sd:
        return None, 0
    if weights is None:
        weights = [1.0] * len(rs)
    a = sum(w * r.get(num, 0) for w, r in zip(weights, rs))
    n = sum(w * r.get(den, 0) for w, r in zip(weights, rs))
    return (None if not n else (a / n - L) / sd), sum(r.get(den, 0) for r in rs)


def est_inputs(view, s, w, team, game_id, name, kind, ftn):
    """The estimate's inputs for a defense before week w of season s (decision 7): (inputs, dropbacks to date)."""
    tag = None if s < view.season else view.week   # live, what is visible depends on the view's week (PFR lag)
    return _memo(view, ("scheme", "estx", s, w, team, game_id, name, kind, ftn, tag),
                 lambda: _est_inputs(view, s, w, team, game_id, name, kind, ftn))


def _est_inputs(view, s, w, team, game_id, name, kind, ftn):
    prior = prior_value(view, s, team, name, kind)[0]
    devs, db = pbp_devs(view, team, s, w)
    x = [prior] + [devs[n] for n, _, _ in PBP_RATES] + [pfr_blitz_dev(view, team, s, w)]
    if ftn:
        upto = w - 1 if short_week(view, game_id, s, w) else w
        L = ftn_league(view, "scheme_ftn_def", s, upto)
        c = _pool([r for r in _season_recs(view, "scheme_ftn_def", s).get(team, ()) if r["week"] < upto])
        for _, num, den in FTN_DEF:
            n = c.get(den, 0)
            lv = _r(L.get(num, 0), L.get(den, 0)) if L else None
            x.append(0.0 if not n or lv is None else (c.get(num, 0) / n - lv) * n / (n + EST_K))
    return x, db


def est_fit(view, S, kind, ftn):
    """Fitted on defense-weeks of seasons before S (2019 on; FTN model on FTN seasons only)."""
    def build():
        X, y = [], []
        seasons = [s for s in range(FIRST_PRIOR_TARGET, S) if part_season(view, s) is not None
                   and (not ftn or _season_recs(view, "scheme_ftn_def", s))]
        if ftn and len(seasons) < FTN_MIN_SEASONS:
            return None
        for s in seasons:
            callers = {(r["team"], r["game_id"]): r.get("dpc") for r in view.records("callers") if r["season"] == s}
            for team, rs in _season_recs(view, "scheme_part_def", s).items():
                for r in rs:
                    w = r["week"]
                    rs_, L, sd = todate_z(view, s, w, team, kind)
                    t, n = _zwin(rs_, L, sd, kind)
                    if t is None or n < EST_MIN_LAB:
                        continue
                    x, db = est_inputs(view, s, w, team, r["game_id"], callers.get((team, r["game_id"])), kind, ftn)
                    if not db:
                        continue
                    X.append(x)
                    y.append(t)
        f = ols(X, y, ridge=RIDGE, intercept=True) if len(X) >= 50 else None
        return f
    return _memo(view, ("scheme", "est_fit", S, kind, ftn), build)


def estimate_at(view, s, w, team, game_id, name, kind):
    """The estimate for a defense before week w of season s, fitted on seasons before s (FTN model when the team
    has FTN records before w and the fit exists), or None."""
    if w <= 1:
        return None
    ftn = any(r["week"] < w for r in _season_recs(view, "scheme_ftn_def", s).get(team, ()))
    f = est_fit(view, s, kind, True) if ftn else None
    if f is None:
        ftn = False
        f = est_fit(view, s, kind, False)
    if f is None:
        return None
    x, db = est_inputs(view, s, w, team, game_id, name, kind, ftn)
    return f(x) if db else None


def estimate(view, row, name, kind):
    return estimate_at(view, view.season, view.week, row["team"], row.get("game_id"), name, kind)


def walk_forward(view, S, kind):
    """Decision 7b: the estimate against the prior out of sample on each season s before S (never S itself): every
    defense-week of s with EST_MIN_LAB labelled plays to date, the estimate fitted on seasons before s, both
    against the season-to-date z (the oracle's definition, from participation). {s: {n, sse_est, sse_prior, sst}}
    for the seasons with an estimate."""
    def build():
        out = {}
        for s in range(FIRST_PRIOR_TARGET, min(S, view.season)):
            if part_season(view, s) is None:
                continue
            callers = {(r["team"], r["game_id"]): r.get("dpc") for r in view.records("callers") if r["season"] == s}
            acc = [0, 0.0, 0.0, 0.0, 0.0]   # n, sse_est, sse_prior, sum t, sum t^2
            for team, rs in _season_recs(view, "scheme_part_def", s).items():
                for r in rs:
                    w = r["week"]
                    t, n = _zwin(*todate_z(view, s, w, team, kind), kind)
                    if t is None or n < EST_MIN_LAB:
                        continue
                    name = callers.get((team, r["game_id"]))
                    e = estimate_at(view, s, w, team, r["game_id"], name, kind)
                    if e is None:
                        continue
                    p = prior_value(view, s, team, name, kind)[0]
                    acc[0] += 1
                    acc[1] += (t - e) ** 2
                    acc[2] += (t - p) ** 2
                    acc[3] += t
                    acc[4] += t * t
            if acc[0]:
                out[s] = {"n": acc[0], "sse_est": acc[1], "sse_prior": acc[2], "sst": acc[4] - acc[3] ** 2 / acc[0]}
        return out
    return _memo(view, ("scheme", "walk_forward", S, kind), build)


def est_wins(wf):
    """Decision 7b: the estimate is used only when its pooled out-of-sample squared error is below the prior's."""
    n = sum(v["n"] for v in wf.values())
    return bool(n) and sum(v["sse_est"] for v in wf.values()) < sum(v["sse_prior"] for v in wf.values())


# ---------------------------------------------------------------------------------------------- the groups
DEF_NAMES = (["d_man_ps", "d_man_ps_n", "d_sh1_ps"] + [f"d_cov_{sh}_ps" for sh in SHELLS]
             + [f"d_pt_{k}_ps" for k in ("blitz", "rush4", "boxl", "boxh")] + ["d_pers_nickel_ps", "d_pers_dime_ps"]
             + ["d_dpc_id", "d_dpc_games", "d_dpc_career_g", "d_dpc_new", "d_dpc_moved", "d_dpc_same_ps",
                "d_dpc_man", "d_dpc_sh1", "d_dpc_blitz", "d_dpc_man_n"] + [f"d_dpc_cov_{sh}" for sh in SHELLS]
             + ["d_dpc_pass_allowed_ypa", "d_dpc_pass_allowed_deep", "d_dpc_pass_allowed_cpoe"]
             + [f"d_ftn_{n}_{w}" for n, _, _ in FTN_DEF for w in ("l4", "s", "ps")] + ["d_ftn_db_l4_n", "d_ftn_db_s_n"]
             + ["d_man_prior", "d_sh1_prior", "d_man_est", "d_sh1_est", "d_man_best", "d_sh1_best", "d_man_src"])


def caller_pass_allowed(view, team, name):
    """His play-by-play pass defense (decision 5): yards per attempt, deep-target rate and completion over expected
    allowed, each minus its season's league, recency-weighted by game, shrunk by PASS_K dropbacks."""
    if not name:
        return {}
    S = view.season
    games = [(s, w, t, g) for s, w, t, g in _caller_index(view, S, "dpc")["games"].get(name, [])]
    games += [(r["season"], r["week"], team, r["game_id"]) for r in view.records("callers", "team", team)
              if r["season"] == S and r.get("dpc") == name and r["week"] < view.week]
    rows = []
    for s, w, t, gid in games:
        rec = next((r for r in _season_recs(view, "scheme_pbp_def", s).get(t, ()) if r["game_id"] == gid), None)
        if rec is not None:
            rows.append((pbp_league(view, s, 99 if s < S else view.week), rec))
    n = len(rows)
    acc = {}
    for i, (L, r) in enumerate(rows):
        wt = 0.5 ** ((n - 1 - i) / HL_CALLER)
        for name_, num, den in (("ypa", "yds", "att"), ("deep", "deep", "ay_n"), ("cpoe", None, "cp_n")):
            if L.get(name_) is None or not r.get(den):
                continue
            a = acc.setdefault(name_, [0.0, 0.0])
            a[0] += wt * (_pbp_num(r, name_, num) - L[name_] * r[den])
            a[1] += wt * r[den]
    return {k: a[0] / (a[1] + PASS_K) for k, a in acc.items()}


@FS.feature("scheme_def", DEF_NAMES, table="tw", sources=DEF_SRC,
            classes=["season_after", "game", "ftn", "pregame", "lag1"])
def defense(view, row):
    team, S = row["team"], view.season
    out = {n: None for n in DEF_NAMES}
    P = part_season(view, S - 1)
    c = P["team"].get(team) if P else None
    if c:
        out["d_man_ps"], out["d_man_ps_n"] = _z(c, "man", "lab", P), c.get("lab", 0)
        out["d_sh1_ps"] = _z(c, "sh1", "sh_n", P)
        for sh in SHELLS:
            out[f"d_cov_{sh}_ps"] = _dev(c, sh, "sh_n", P)
        for n, k, d in (("blitz", "blitz", "rush_n"), ("rush4", "rush4", "rush_n"), ("boxl", "box_l", "box_n"),
                        ("boxh", "box_h", "box_n")):
            out[f"d_pt_{n}_ps"] = _dev(c, k, d, P)
        out["d_pers_nickel_ps"], out["d_pers_dime_ps"] = _dev(c, "nickel", "pers_n", P), _dev(c, "dime", "pers_n", P)
    name = caller_of(view, team, row.get("game_id"))
    m = caller_meta(view, team, name)
    out.update({"d_dpc_id": m["id"], "d_dpc_games": m["games"], "d_dpc_career_g": m["career_g"],
                "d_dpc_new": m["new"], "d_dpc_moved": m["moved"], "d_dpc_same_ps": m["same_ps"]})
    if name:
        car = caller_career(view, name, S)
        if car.get("n"):
            out["d_dpc_man"], out["d_dpc_sh1"], out["d_dpc_blitz"] = car.get("man"), car.get("sh1"), car.get("blitz")
            for sh in SHELLS:
                out[f"d_dpc_cov_{sh}"] = car.get(sh)
        out["d_dpc_man_n"] = round(car.get("n", 0.0), 1)
        pa = caller_pass_allowed(view, team, name)
        for k in ("ypa", "deep", "cpoe"):
            out[f"d_dpc_pass_allowed_{k}"] = pa.get(k)
    upto = ftn_upto(view, row)
    recs = view.records("scheme_ftn_def", "team", team)
    if any(r["season"] in (S, S - 1) for r in recs):
        f, cur = ftn_windows(view, "scheme_ftn_def", recs, FTN_DEF, S, upto, "d_ftn_")
        out.update(f)
        out["d_ftn_db_l4_n"], out["d_ftn_db_s_n"] = _sum(cur[-4:], "db"), _sum(cur, "db")
    srcs = {}
    for kind in ("man", "sh1"):
        pv, srcs[kind] = prior_value(view, S, team, name, kind) if S - 1 >= FIRST_PART else (None, 4)
        est = estimate(view, row, name, kind) if view.week > 1 else None
        out[f"d_{kind}_prior"], out[f"d_{kind}_est"] = pv, est
    # decision 7b: single-high always reads the prior; man reads the estimate only when it beat the prior out of
    # sample on the seasons before this one
    use = out["d_man_est"] is not None and est_wins(walk_forward(view, S, "man"))
    out["d_man_best"] = out["d_man_est"] if use else out["d_man_prior"]
    out["d_sh1_best"] = out["d_sh1_prior"]
    out["d_man_src"] = 0 if measured_this_season(view, team) else 1 if use else srcs["man"]
    return out


OFF_NAMES = (["t_opc_id", "t_opc_games", "t_opc_new", "t_opc_moved"]
             + [f"t_ftn_{n}_{w}" for n, _, _ in FTN_OFF for w in ("l4", "s", "ps")] + ["t_ftn_plays_s_n"]
             + [f"t_pers_{g}_ps" for g in ("11", "12", "21", "13", "10")])


@FS.feature("scheme_off", OFF_NAMES, table="tw", sources=["scheme_part_off", "scheme_ftn_off", "callers", "schedule"],
            classes=["season_after", "ftn", "pregame"])
def offence(view, row):
    team, S = row["team"], view.season
    out = {n: None for n in OFF_NAMES}
    name = caller_of(view, team, row.get("game_id"), "opc")
    m = caller_meta(view, team, name, "opc")
    out.update({"t_opc_id": m["id"], "t_opc_games": m["games"], "t_opc_new": m["new"], "t_opc_moved": m["moved"]})
    recs = view.records("scheme_ftn_off", "team", team)
    if any(r["season"] in (S, S - 1) for r in recs):
        f, cur = ftn_windows(view, "scheme_ftn_off", recs, FTN_OFF, S, ftn_upto(view, row), "t_ftn_")
        out.update(f)
        out["t_ftn_plays_s_n"] = _sum(cur, "plays")
    P = part_season(view, S - 1)
    c = P["off"].get(team) if P else None
    if c and c.get("pers_n"):
        for g in ("11", "12", "21", "13", "10"):
            L = P["L"].get("p" + g)
            out[f"t_pers_{g}_ps"] = None if L is None else c.get("p" + g, 0) / c["pers_n"] - L
    return out


# ---------------------------------------------------------------------------------------------- players
def player_league(view, s):
    """Season s's league sums over every participation player-game (for the per-season type means)."""
    if s >= view.season:
        return None

    def build():
        tot = {}
        for r in view.records("scheme_part_player"):
            if r["season"] == s:
                for k, v in r.items():
                    if isinstance(v, (int, float)) and k not in ("week", "season"):
                        tot[k] = tot.get(k, 0) + v
        return tot or None
    return _memo(view, ("scheme", "plL", s), build)


SPLIT_NAMES = ["p_ppt_man_d", "p_ppt_zone_d", "p_ppt_sh1_d", "p_ppt_sh2_d", "p_cov_n_man", "p_cov_n_zone",
               "p_tps_man_d", "p_tps_zone_d"]
ROUTE_NAMES = [f"p_route_{g}_{w}" for g in ("deep", "short", "in", "out") for w in ("ps", "c")] + ["p_route_c_n"]
RSH_NAMES = ["p_rsh_ps", "p_rsh_c", "p_tprr_ps", "p_tprr_c", "p_rsh_ps_n"]
QB_NAMES = ["p_qbcov_ypa_man_d", "p_qbcov_ypa_zone_d", "p_qbcov_sack_blitz_d", "p_qbcov_n_man", "p_qbcov_n_zone"]
FTN_REC_NAMES = [f"p_ftn_{n}_{w}" for n, _, _ in FTN_REC for w in ("s", "ps")] + ["p_ftn_tgt_s_n", "p_ftn_tgt_ps_n"]


def _team_db(view, s):
    """{(game_id, team): offence dropbacks} for a completed participation season."""
    def build():
        return {(r["game_id"], r["team"]): r.get("db", 0) for rs in _season_recs(view, "scheme_part_off", s).values()
                for r in rs}
    return _memo(view, ("scheme", "teamdb", s), build)


def _split(recs, view, a, b, k, num_pref="pts_", den_pref="tgt_"):
    """(type a split, type b split, n_a, n_b) by decision 9: residual against each season's league type mean."""
    ra = rb = na = nb = 0.0
    for r in recs:
        L = player_league(view, r["season"])
        if not L:
            continue
        for t, acc in ((a, "a"), (b, "b")):
            n = r.get(den_pref + t, 0)
            if not n or not L.get(den_pref + t):
                continue
            res = r.get(num_pref + t, 0) - n * L.get(num_pref + t, 0) / L[den_pref + t]
            if acc == "a":
                ra, na = ra + res, na + n
            else:
                rb, nb = rb + res, nb + n
    if na + nb == 0:
        return 0.0, 0.0, 0, 0
    R = (ra + rb) / (na + nb)
    da = (ra / na - R) * na / (na + k) if na else 0.0
    db = (rb / nb - R) * nb / (nb + k) if nb else 0.0
    return da, db, int(na), int(nb)


def _tps(recs, view):
    tm = tz = rm = rz = em = ez = 0.0
    tot_t = sum(r.get("tgt_man", 0) + r.get("tgt_zone", 0) for r in recs)
    tot_r = sum(r.get("rt_man", 0) + r.get("rt_zone", 0) for r in recs)
    if not tot_r:
        return 0.0, 0.0
    his = tot_t / tot_r
    for r in recs:
        L = player_league(view, r["season"])
        if not L:
            continue
        lt = _r(L.get("tgt_man", 0) + L.get("tgt_zone", 0), L.get("rt_man", 0) + L.get("rt_zone", 0))
        for t in ("man", "zone"):
            lr = _r(L.get("tgt_" + t, 0), L.get("rt_" + t, 0))
            if not lt or lr is None:
                continue
            e = r.get("rt_" + t, 0) * his * lr / lt
            if t == "man":
                tm, rm, em = tm + r.get("tgt_man", 0), rm + r.get("rt_man", 0), em + e
            else:
                tz, rz, ez = tz + r.get("tgt_zone", 0), rz + r.get("rt_zone", 0), ez + e
    dm = (tm - em) / rm * rm / (rm + TPS_K) if rm else 0.0
    dz = (tz - ez) / rz * rz / (rz + TPS_K) if rz else 0.0
    return dm, dz


def receiver_hist(view, pid):
    """Decision 9 and the route columns, from every participation season before the row's (memo by season)."""
    S = view.season

    def build():
        recs = [r for r in view.records("scheme_part_player", "pid", pid) if r["season"] < S]
        out = dict.fromkeys(SPLIT_NAMES + ROUTE_NAMES + RSH_NAMES)
        a, b, na, nb = _split(recs, view, "man", "zone", SPLIT_K)
        out.update(p_ppt_man_d=a, p_ppt_zone_d=b, p_cov_n_man=na, p_cov_n_zone=nb)
        a, b, _, _ = _split(recs, view, "sh1", "sh2", SPLIT_K)
        out.update(p_ppt_sh1_d=a, p_ppt_sh2_d=b)
        out["p_tps_man_d"], out["p_tps_zone_d"] = _tps(recs, view)
        for win, rs in (("ps", [r for r in recs if r["season"] == S - 1]), ("c", recs)):
            n = sum(r.get("r_n", 0) for r in rs)
            for g in ("deep", "short", "in", "out"):
                if not n:
                    continue
                dev = 0.0
                for r in rs:
                    L = player_league(view, r["season"])
                    if L and L.get("r_n"):
                        dev += r.get("r_" + g, 0) - r.get("r_n", 0) * L.get("r_" + g, 0) / L["r_n"]
                out[f"p_route_{g}_{win}"] = dev / n
            if win == "c":
                out["p_route_c_n"] = n
            tdb = 0
            for r in rs:
                tdb += _team_db(view, r["season"]).get((r["game_id"], r["team"]), 0)
            rt, tg = _sum(rs, "rt"), _sum(rs, "tgt")
            out[f"p_rsh_{win}"] = _r(rt, tdb)
            out[f"p_tprr_{win}"] = _r(tg, rt)
            if win == "ps":
                out["p_rsh_ps_n"] = tdb
        return out
    return _memo(view, ("scheme", "recv", pid, S), build)


def qb_hist(view, pid):
    S = view.season

    def build():
        recs = [r for r in view.records("scheme_part_player", "pid", pid) if r["season"] < S]
        a, b, na, nb = _split(recs, view, "man", "zone", QB_K, "qyds_", "qatt_")
        ra = n_a = r_all = n_all = 0.0
        for r in recs:
            L = player_league(view, r["season"])
            if not L or not L.get("qdb") or not L.get("qdb_bl"):
                continue
            ra += r.get("qsk_bl", 0) - r.get("qdb_bl", 0) * L.get("qsk_bl", 0) / L["qdb_bl"]
            n_a += r.get("qdb_bl", 0)
            r_all += r.get("qsk", 0) - r.get("qdb", 0) * L.get("qsk", 0) / L["qdb"]
            n_all += r.get("qdb", 0)
        sk = (ra / n_a - r_all / n_all) * n_a / (n_a + QB_K) if n_a and n_all else 0.0
        return {"p_qbcov_ypa_man_d": a, "p_qbcov_ypa_zone_d": b, "p_qbcov_sack_blitz_d": sk,
                "p_qbcov_n_man": na, "p_qbcov_n_zone": nb}
    return _memo(view, ("scheme", "qb", pid, S), build)


@FS.feature("scheme_player", SPLIT_NAMES + ROUTE_NAMES + RSH_NAMES, positions=RECV,
            sources=["scheme_part_player", "scheme_part_off"], classes=["season_after"])
def receiver(view, row):
    return receiver_hist(view, row["pid"])


@FS.feature("scheme_player", FTN_REC_NAMES, positions=RECV, sources=["scheme_ftn_player", "schedule"],
            classes=["ftn", "pregame"])
def receiver_ftn(view, row):
    S = view.season
    recs = view.records("scheme_ftn_player", "pid", row["pid"])
    if not any(r["season"] in (S, S - 1) for r in recs):
        return {}
    upto = ftn_upto(view, row)
    f, cur = ftn_windows(view, "scheme_ftn_player", recs, FTN_REC, S, upto, "p_ftn_")
    out = {k: v for k, v in f.items() if not k.endswith("_l4")}
    out["p_ftn_tgt_s_n"] = _sum(cur, "tgt")
    out["p_ftn_tgt_ps_n"] = _sum([r for r in recs if r["season"] == S - 1], "tgt")
    return out


@FS.feature("scheme_player", QB_NAMES, positions=["QB"], sources=["scheme_part_player"], classes=["season_after"])
def quarterback(view, row):
    return qb_hist(view, row["pid"])


# ---------------------------------------------------------------------------------------------- oracle
ORACLE_NAMES = ["d_oo_man_s", "d_oo_man_l3", "d_oo_man_l6", "d_oo_man_h4", "d_oo_man_n", "d_oo_sh1_s", "d_oo_sh1_l3"]


@FS.feature("scheme_oracle", ORACLE_NAMES, table="tw", sources=["scheme_oracle_def"], classes=["game"], usable=False)
def oracle(view, row):
    out = {}
    for kind in ("man", "sh1"):
        rs, L, sd = todate_z(view, view.season, view.week, row["team"], kind)
        z, n = _zwin(rs, L, sd, kind)
        out[f"d_oo_{kind}_s"] = z
        out[f"d_oo_{kind}_l3"] = _zwin(rs[-3:], L, sd, kind)[0]
        if kind == "man":
            out["d_oo_man_n"] = n
            out["d_oo_man_l6"] = _zwin(rs[-6:], L, sd, kind)[0]
            k = len(rs)
            out["d_oo_man_h4"] = _zwin(rs, L, sd, kind, [0.5 ** ((k - 1 - i) / 4.0) for i in range(k)])[0]
    return out


# The estimate's out-of-sample quality: no measured gain, selection-sensitive. Pooled 2023-2025 (tw rows with 40+
# labelled plays to date against the oracle's season-to-date truth; python3 scripts/fs_facts_scheme.py quality 2023
# 2024 2025; 5 Dec 2026, 1,471 rows): man +0.016 R^2 over the prior only at RIDGE 100 (ridge 1/10/1000: -0.005,
# 0.000, +0.001; FTN_MIN_SEASONS 1: -0.035); single-high loses to the prior at every setting. Per season, from
# `walk_forward` (each season's estimate fitted on the seasons before it, RIDGE 100, every defense-week with 40+
# labelled plays to date), R^2 of the estimate / the prior. RIDGE and FTN_MIN_SEASONS were chosen after seeing
# 2020-25, so the estimate's side is optimistic. Hence decision 7b: d_sh1_best is the prior; d_man_best is the
# estimate only when `est_wins` on the seasons before the row's (live data, 5 Dec 2026: the prior for 2019-21,
# the estimate from Week 2 for 2022-26).
FS.describe_group("scheme_def", estimate_quality={
    "verdict": "no measured gain, selection-sensitive",
    "seasons": "2023-2025", "rows": 1471,
    "d_man_est": {"r2": 0.209, "corr": 0.468}, "d_man_prior": {"r2": 0.193, "corr": 0.451},
    "d_sh1_est": {"r2": 0.132, "corr": 0.401}, "d_sh1_prior": {"r2": 0.218, "corr": 0.487},
    "r2_gain_over_prior": {"man": 0.016, "sh1": -0.086},
    "man_gain_by_ridge": {"1": -0.005, "10": 0.000, "100": 0.016, "1000": 0.001, "ftn_min_seasons_1": -0.035},
    "walk_forward_r2_est_prior": {
        "man": {"2020": [0.370, 0.447], "2021": [0.501, 0.247], "2022": [0.327, 0.146], "2023": [0.045, 0.086],
                "2024": [0.265, 0.226], "2025": [0.315, 0.267]},
        "sh1": {"2020": [0.267, 0.266], "2021": [0.231, 0.136], "2022": [0.396, 0.446], "2023": [0.110, 0.059],
                "2024": [-0.058, 0.109], "2025": [0.344, 0.494]}},
    "best_rule": "d_sh1_best = d_sh1_prior; d_man_best = d_man_est only when it beats the prior walk-forward on "
                 "the seasons before the row's (pooled squared error), else d_man_prior",
    "d_man_best_by_season": {"2019": "prior", "2020": "prior", "2021": "prior", "2022": "estimate",
                             "2023": "estimate", "2024": "estimate", "2025": "estimate", "2026": "estimate"}})
FS.describe_group("scheme_oracle", note="diagnostic only: in-season coverage labels as if published weekly "
                  "(never true); usable = false, matrix() refuses them")

FS.interaction("x_cov_edge", "(p_ppt_man_d - p_ppt_zone_d) * o_man_best")
FS.interaction("x_cov_edge_tps", "(p_tps_man_d - p_tps_zone_d) * o_man_best")
FS.interaction("x_sh_edge", "(p_ppt_sh1_d - p_ppt_sh2_d) * o_sh1_best")
FS.interaction("x_qb_cov", "(p_qbcov_ypa_man_d - p_qbcov_ypa_zone_d) * o_man_best")
