"""fsg/role.py: play-by-play role detail (design: reports/foundation_design.md 1.3, 1.5, 3.3; job 5 of section 7).

Reads the facts `pbp_player` and `pbp_team` (scripts/fs_facts_pbp.py), plus `player_stats` (which games a player
played), `team_stats` (which games a team played) and `schedule` (head coaches). Groups:

  role       (pw) a player's role mix: target depth and location, end zone, inside-10 and inside-5, third and fourth
             down, two-minute, neutral and trailing shares of his team's targets and carries, run gaps; his team's
             trailing-pass share in his last games (`p_trail_*`); the dropped RB inputs (`p_role_*`: carry and
             RB-target share, targets per opportunity, carry-share volatility, third-down and two-minute touch
             shares over research_rb's six-game window); `p_role_pbp_missing_l4` / `_s`: his played games (last 4,
             this season) missing from the play-by-play (decision 2b; a game not yet published is not counted, 2c)
  role_team  (tw) the offence's neutral pass rate, trailing-pass share, inside-10 plays, end-zone targets, depth,
             RB target and carry shares, the top back's carry share (team and head coach: `t_rb1_share_*`);
             `t_pbp_missing_l4` / `_s`: the team's played games without play-by-play. `t_rb_car_sh` and
             `t_rb1_share` divide by carries as play-by-play counts them: the team's `car` includes QB scrambles
             (and every other run play with a rusher, kneels out), so the backs' share is of all carries, not of
             designed runs

Names: `p_pbp_adot` is the mean air yards of his targets *that carry air yards* (play-by-play's `air_yards`;
`tgt_ay / tgt_ay_n`). It is not the player group's `p_adot` (nflverse's receiving air yards over *all* his
targets, so a target without air yards counts as 0 there): close, but a distinct metric. Every name starts with
one of `PREFIXES`.

Windows (3.3): l4 (his last 4 games played), s (this season), ps (last season), h4 (every game, half-life 4 games
played); `_n` (the denominator behind the rate: targets, carries, team plays or games) at l4, s and ps, except
where another column holds the same count (decision 6).

Decisions (the simplest reading where the design left a choice):
 1. A rate over a window is pooled (sum of numerators / sum of denominators), never a mean of per-game rates;
    a per-game count (`_g`) is the mean over games played. No denominator -> null, `_n` = 0.
 2. Games played: the player group's rule (fsg/player.py decision 1, as own_model.History): a game he played is a
    weekly stats line (`player_stats`); a team's played games are its `team_stats` lines. A `pbp_player` record of
    a game without his stats line is not read (it still counts in his team's totals). A played game without
    targets or carries counts as zeros.
 2b. A played game without play-by-play keeps its place when play-by-play has published a later game (a game
    missing from the file: a true hole): windows are never shifted past it. A window holding such a game is null
    (value and `_n`): l4 and s (and ps) when any of their games lacks it, h4 when one of the last 4 does (older
    ones are left out of its sums), `p_trail_*` and `p_role_*` when one of their games does.
    `p_role_pbp_missing_l4` / `_s` and `t_pbp_missing_l4` / `_s` count those games (3.4: missing -> null, with a
    flag).
 2c. A played game play-by-play hasn't published yet (`AsOf.published("pbp_team", game)`: no record of it and
    none of a later game; live, nflverse publishes the play-by-play hours after the stats) is not one of its
    games, as fsg/player.py decision 13 and fsg/team.py decision 1 read the other late sources: every window,
    season windows included, reads the games it has published, as a history row (every source caught up) does,
    instead of nulling. Such a game is not counted by the `*_pbp_missing_*` flags. Before this rule, next week's
    rows built on Sunday night nulled `p_trail_l4` for 128 of 224 rows of teams that had played, and the season
    windows (`p_pbp_adot_s`) for 139.
 3. Receiving metrics on RB, WR and TE rows; rushing metrics on QB and RB rows; `p_trail_*` on all four; `p_role_*`
    on RB rows only. A column is null on other positions (the store's rule 7).
 4. `p_role_*` keep research_rb's window: his last 6 games this season, or, with fewer than 4 this season, his last
    6 over this and last season. Carry share and RB-target share are per-game means over games where his team's
    backs had a carry (a target); volatility is their population SD with 3+ games, else null.
 5. Head coach (`t_rb1_share_hc`): the coach of the row's game (schedule, known before kickoff) and every visible
    team-game he coached, any team, from the first cached season. The coach of a past game comes from that game's
    schedule record; schedule records of the row's own week are never read for past games.
 6. Counts (`_n`) another column already holds are not stored (`SHARED_N`, `SHARED_N_ONE`): the target-depth and
    location shares' counts are the player group's `p_den_targets_<w>_n` (`p_tgt_mdl_sh` divides by targets with a
    location, equal to targets in every 2025 row); the per-game counts' (`p_tgt_ez_g`, `p_car_i10_g`, `p_car_i5_g`)
    are `p_games_<w>_n`; the team's per-game counts share one: `t_ez_tgt_g_l4_n` and `_ps_n`, and `t_vol_n_s`
    (team.py) for this season. Same denominator, same window (job 10, the 2020-26 screen): the run-gap shares'
    count (`p_car_tackle_sh`, `p_car_guard_sh`, `p_car_mid_sh`: carries with a run gap) is `p_car_end_sh_<w>_n`;
    the team's RB-target share's (`t_rb_tgt_sh`: team targets) is `t_deep_sh_<w>_n`. Each was equal on every 2025 row where both apply. The one difference: a window
    holding a game without play-by-play nulls this module's count (decision 2b), not the shared one; the
    `*_pbp_missing_*` flags carry that.
Standard library only.
"""
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import features_store as FS  # noqa: E402

WINDOWS = ("l4", "s", "ps", "h4")
N_WINDOWS = ("l4", "s", "ps")
HALF_LIFE = 4.0
RECV_POS = ("RB", "WR", "TE")
RUSH_POS = ("QB", "RB")
ALL_POS = ("QB", "RB", "WR", "TE")
SITU = ("i10", "i5", "3d", "2m", "neu", "trail")
# Every column this module registers starts with one of these (tests.test_fs_role checks it): the player group
# (fsg/player.py) owns the other p_ names, so a play-by-play metric that echoes one of its names takes `p_pbp_`.
PREFIXES = ("p_pbp_", "p_tgt_", "p_car_", "p_trail_", "p_role_", "t_")

# (name, numerator, denominator, kind): kind "own" (his record), "team" (his team's that game), "game" (games)
RECV = [("p_pbp_adot", "tgt_ay", "tgt_ay_n", "own"),
        ("p_tgt_beh_sh", "tgt_beh", "tgt", "own"),
        ("p_tgt_short_sh", "tgt_short", "tgt", "own"),
        ("p_tgt_inter_sh", "tgt_mid", "tgt", "own"),
        ("p_tgt_deep_sh", "tgt_deep", "tgt", "own"),
        ("p_tgt_mdl_sh", "tgt_middle", "tgt_loc_n", "own"),
        ("p_tgt_ez_g", "tgt_ez", None, "game"),
        ("p_tgt_ez_tsh", "tgt_ez", "tgt_ez", "team")] + \
       [(f"p_tgt_{x}_tsh", f"tgt_{x}", f"tgt_{x}", "team") for x in SITU]
RUSH = [("p_car_i10_g", "car_i10", None, "game"),
        ("p_car_i5_g", "car_i5", None, "game")] + \
       [(f"p_car_{x}_tsh", f"car_{x}", f"car_{x}", "team") for x in SITU] + \
       [("p_car_end_sh", "car_end", "car_gap_n", "own"),
        ("p_car_tackle_sh", "car_tackle", "car_gap_n", "own"),
        ("p_car_guard_sh", "car_guard", "car_gap_n", "own"),
        ("p_car_mid_sh", "car_mid", "car_gap_n", "own")]
TEAM = [("t_neu_pass_rate", "neu_db", ("neu_db", "neu_rush")),
        ("t_trail_sh", "pa_trail", "pa"),
        ("t_i10_plays_g", "plays_i10", None),
        ("t_ez_tgt_g", "tgt_ez", None),
        ("t_deep_sh", "tgt_deep", "tgt"),
        ("t_adot", "tgt_ay", "tgt_ay_n"),
        ("t_rb_tgt_sh", "rb_tgt", "tgt"),
        ("t_rb_car_sh", "rb_car", "car"),
        ("t_rb1_share", "rb1_car", "rb_car")]
ROLE = ("p_role_csh_l6", "p_role_rtsh_l6", "p_role_tpo_l6", "p_role_cvol_l6", "p_role_3d_l6", "p_role_2m_l6",
        "p_role_l6_n")


# Counts not stored: each equals a count another column already holds (decision 6)
SHARED_N = {**{f"p_tgt_{x}_sh": "p_den_targets_{w}_n" for x in ("beh", "short", "inter", "deep", "mdl")},
            "p_tgt_ez_g": "p_games_{w}_n", "p_car_i10_g": "p_games_{w}_n", "p_car_i5_g": "p_games_{w}_n",
            "t_i10_plays_g": "t_ez_tgt_g_{w}_n (l4, ps); t_vol_n_s (s)",
            # same denominator in the same window, so the same count by construction (job 10's full-build screen)
            **{f"p_car_{x}_sh": "p_car_end_sh_{w}_n" for x in ("tackle", "guard", "mid")},
            "t_rb_tgt_sh": "t_deep_sh_{w}_n"}
SHARED_N_ONE = {("t_ez_tgt_g", "s"): "t_vol_n_s"}


def _keeps_n(name, w) -> bool:
    return name not in SHARED_N and (name, w) not in SHARED_N_ONE


def names(metrics):
    return [f"{m[0]}_{w}" for m in metrics for w in WINDOWS] + \
        [f"{m[0]}_{w}_n" for m in metrics for w in N_WINDOWS if _keeps_n(m[0], w)]


def _get(rec, k):
    if isinstance(k, tuple):
        return sum(rec.get(x, 0) for x in k)
    return rec.get(k, 0)


def _missing(g):
    """A played game without play-by-play (decision 2b): its team record is None."""
    return g[2] is None


def _whole(gs):
    """[(1, game)] over the games, or None when one lacks play-by-play."""
    return None if any(_missing(g) for g in gs) else [(1.0, g) for g in gs]


def _windows(games, season):
    """{window: [(weight, game)] or None (decision 2b)} over games (oldest first), each game (season, own record,
    team record or None)."""
    n = len(games)
    l4 = _whole(games[-4:])
    return {"l4": l4,
            "s": _whole([g for g in games if g[0] == season]),
            "ps": _whole([g for g in games if g[0] == season - 1]),
            "h4": None if l4 is None else [(0.5 ** ((n - 1 - i) / HALF_LIFE), g) for i, g in enumerate(games)
                                           if not _missing(g)]}


def _rates(metrics, games, season, own_of, team_of):
    out = {}
    win = _windows(games, season)
    for name, num, den, kind in metrics:
        for w, gs in win.items():
            if gs is None:
                out[f"{name}_{w}"] = None
                if w in N_WINDOWS and _keeps_n(name, w):
                    out[f"{name}_{w}_n"] = None
                continue
            a = b = 0.0
            for wt, g in gs:
                a += wt * _get(own_of(g), num)
                b += wt * (1.0 if kind == "game" else _get(own_of(g) if kind == "own" else team_of(g), den))
            out[f"{name}_{w}"] = a / b if b > 0 else None
            if w in N_WINDOWS and _keeps_n(name, w):
                out[f"{name}_{w}_n"] = b
    return out


def played_games(view, pid):
    """[(season, week, game_id, team, own pbp record or {}, team pbp record or None)], oldest first: decisions 2,
    2b (None: the game has no play-by-play for his team) and 2c (a game play-by-play hasn't published is left out)."""
    own = {r["game_id"]: r for r in view.records("pbp_player", "pid", pid)}
    played = {}
    for r in view.records("player_stats", "pid", pid):
        if r.get("game_id"):
            played.setdefault(r["game_id"], (r["season"], r["week"], r.get("team")))
    out = []
    for gid, (s, w, t) in played.items():
        if gid in own:
            t = own[gid]["team"]
        tr = [x for x in view.records("pbp_team", "game_id", gid) if x["team"] == t]
        if not tr and not view.published("pbp_team", gid):
            continue   # decision 2c
        out.append((s, w, gid, t, own.get(gid, {}), tr[0] if tr else None))
    out.sort(key=lambda g: (g[0], g[1]))
    return out


def _games(view, row):
    key = ("role_games", row["pid"], view.season, view.week)
    hit = view.memo.get(key)
    if hit is None:
        hit = view.memo[key] = [(g[0], g[4], g[5]) for g in played_games(view, row["pid"])]
    return hit


SRC = ["pbp_player", "pbp_team", "player_stats"]
_OWN = lambda g: g[1]   # noqa: E731
_TEAM = lambda g: g[2]  # noqa: E731


@FS.feature("role", names(RECV), positions=RECV_POS, sources=SRC,
            classes=["game"])
def receiving(view, row):
    return _rates(RECV, _games(view, row), row["season"], _OWN, _TEAM)


@FS.feature("role", names(RUSH), positions=RUSH_POS, sources=SRC,
            classes=["game"])
def rushing(view, row):
    return _rates(RUSH, _games(view, row), row["season"], _OWN, _TEAM)


@FS.feature("role", ["p_trail_l1", "p_trail_l4", "p_trail_l4_n"], positions=ALL_POS,
            sources=SRC, classes=["game"])
def trailing(view, row):
    """His team's share of pass attempts thrown while trailing by 9+, in his last game and his last 4 (rule 3's
    reason: a game whose volume came from chasing)."""
    games = _games(view, row)
    out = {}
    for name, gs in (("l1", games[-1:]), ("l4", games[-4:])):
        if any(_missing(g) for g in gs):
            out[f"p_trail_{name}"] = None
            continue
        a = sum(g[2].get("pa_trail", 0) for g in gs)
        b = sum(g[2].get("pa", 0) for g in gs)
        out[f"p_trail_{name}"] = a / b if b else None
    out["p_trail_l4_n"] = None if any(_missing(g) for g in games[-4:]) else sum(g[2].get("pa", 0) for g in games[-4:])
    return out


@FS.feature("role", ["p_role_pbp_missing_l4", "p_role_pbp_missing_s"], positions=ALL_POS, sources=SRC,
            classes=["game"])
def pbp_missing(view, row):
    """His played games without play-by-play (decision 2b): in his last 4, and this season."""
    games = _games(view, row)
    return {"p_role_pbp_missing_l4": sum(1 for g in games[-4:] if _missing(g)),
            "p_role_pbp_missing_s": sum(1 for g in games if g[0] == row["season"] and _missing(g))}


@FS.feature("role", list(ROLE), positions=["RB"], sources=SRC,
            classes=["game"])
def rb_role(view, row):
    """research_rb's dropped inputs (decision 4)."""
    games, s = _games(view, row), row["season"]
    cur = [g for g in games if g[0] == s][-6:]
    win = cur if len(cur) >= 4 else [g for g in games if g[0] >= s - 1][-6:]
    if any(_missing(g) for g in win):   # decision 2b
        return {**{k: None for k in ROLE}, "p_role_l6_n": len(win)}
    shs = [g[1].get("car", 0) / g[2]["rb_car"] for g in win if g[2].get("rb_car", 0) > 0]
    rts = [g[1].get("tgt", 0) / g[2]["rb_tgt"] for g in win if g[2].get("rb_tgt", 0) > 0]
    tgt = sum(g[1].get("tgt", 0) for g in win)
    car = sum(g[1].get("car", 0) for g in win)
    t3 = sum(g[1].get("tgt_3d", 0) + g[1].get("car_3d", 0) for g in win)
    t2 = sum(g[1].get("tgt_2m", 0) + g[1].get("car_2m", 0) for g in win)
    opp = tgt + car
    return {"p_role_csh_l6": statistics.mean(shs) if shs else None,
            "p_role_rtsh_l6": statistics.mean(rts) if rts else None,
            "p_role_tpo_l6": tgt / opp if opp else None,
            "p_role_cvol_l6": statistics.pstdev(shs) if len(shs) >= 3 else None,
            "p_role_3d_l6": t3 / opp if opp else None,
            "p_role_2m_l6": t2 / opp if opp else None,
            "p_role_l6_n": len(win)}


TEAM_M = [(n, num, den, "game" if den is None else "own") for n, num, den in TEAM]


def team_games(view, team):
    """[(season, pbp_team record or None, the same)], oldest first: every game with a team_stats line (decisions 2,
    2b) that play-by-play has published (2c), memo per as-of week."""
    key = ("role_tgames", team, view.season, view.week)
    hit = view.memo.get(key)
    if hit is None:
        pbp = {r["game_id"]: r for r in view.records("pbp_team", "team", team)}
        seen = {}
        for r in view.records("team_stats", "team", team):
            if r.get("game_id"):
                seen.setdefault(r["game_id"], (r["season"], r["week"]))
        hit = view.memo[key] = [(s, pbp.get(gid), pbp.get(gid))
                                for gid, (s, w) in sorted(seen.items(), key=lambda x: x[1])
                                if gid in pbp or view.published("pbp_team", gid)]
    return hit


@FS.feature("role_team", names(TEAM_M), table="tw", sources=["pbp_team", "team_stats"], classes=["game"])
def team_role(view, row):
    return _rates(TEAM_M, team_games(view, row["team"]), row["season"], _OWN, _OWN)


@FS.feature("role_team", ["t_pbp_missing_l4", "t_pbp_missing_s"], table="tw", sources=["pbp_team", "team_stats"],
            classes=["game"])
def team_pbp_missing(view, row):
    """The team's played games without play-by-play (decision 2b): its last 4, and this season."""
    games = team_games(view, row["team"])
    return {"t_pbp_missing_l4": sum(1 for g in games[-4:] if _missing(g)),
            "t_pbp_missing_s": sum(1 for g in games if g[0] == row["season"] and _missing(g))}


def _coach(rec, team):
    if not rec:
        return None
    return rec.get("home_coach") if rec.get("home") == team else rec.get("away_coach") if rec.get("away") == team \
        else None


def _coach_table(view):
    """{coach: [top back's carries, backs' carries, games]} over every visible past team-game (memo per as-of week)."""
    key = ("role_hc", view.season, view.week)
    hit = view.memo.get(key)
    if hit is not None:
        return hit
    cut = (view.season, view.week)
    coach = {}
    for g in view.records("schedule"):
        # Redundant, kept for clarity: a game of the row's own week maps a coach to a pbp_team record the view
        # cannot see (class game), so `<=` here would change nothing (no test can tell them apart).
        if g["known"] < cut:
            coach[(g["game_id"], g.get("home"))] = g.get("home_coach")
            coach[(g["game_id"], g.get("away"))] = g.get("away_coach")
    out = {}
    for r in view.records("pbp_team"):
        c = coach.get((r["game_id"], r["team"]))
        if c and r.get("rb_car", 0) > 0:
            a = out.setdefault(c, [0, 0, 0])
            a[0] += r.get("rb1_car", 0)
            a[1] += r["rb_car"]
            a[2] += 1
    view.memo[key] = out
    return out


@FS.feature("role_team", ["t_rb1_share_hc", "t_rb1_share_hc_n"], table="tw", sources=["pbp_team", "schedule"],
            classes=["game", "pregame"])
def coach_rb1(view, row):
    """The top back's share of the backs' carries in the games the row's head coach coached before this week."""
    c = _coach(view.game(row["game_id"]), row["team"])
    a = _coach_table(view).get(c) if c else None
    return {"t_rb1_share_hc": a[0] / a[1] if a and a[1] else None, "t_rb1_share_hc_n": a[2] if a else 0}
